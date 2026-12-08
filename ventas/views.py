from decimal import Decimal
from urllib.parse import urlencode

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum
from django.utils import timezone
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.generic import FormView

from caja.services import caja_para_cobrar
from catalogo.consultas import con_stock
from catalogo.models import Categoria, Producto
from configuracion.models import Configuracion
from nucleo import cantidad, dinero, mensaje_error, paginar
from usuarios.mixins import PermisoRequeridoMixin
from ventas.carrito import agregar, leer, quitar, restar, vaciar
from ventas.forms import ConfirmarVentaForm, LineaForm
from ventas.models import DetalleVenta, Venta
from ventas.services import anular_venta, registrar_venta


def _sin_caja(request):
    if request.user.has_perm("caja.abrir_caja"):
        messages.error(request, "Abre la caja antes de cobrar.")
        return redirect("caja:abrir")
    messages.error(request, "El administrador tiene que abrir la caja antes de cobrar.")
    return redirect("ventas:vender")


def _resolver(lineas):
    resueltas = []
    for linea in lineas:
        producto = Producto.objects.filter(barcode=linea["barcode"]).first()
        cantidad = Decimal(linea["cantidad"])
        precio = producto.precio_venta if producto else None
        subtotal = dinero(cantidad * precio) if precio is not None else None
        resueltas.append(
            {
                "barcode": linea["barcode"],
                "cantidad": cantidad,
                "producto": producto,
                "subtotal": subtotal,
            }
        )
    return resueltas


def _consulta(request):
    return request.GET.get("q", request.POST.get("q", "")).strip()


def _categoria_id(request):
    valor = request.GET.get("categoria", request.POST.get("categoria", "")).strip()
    if valor.isdigit():
        return int(valor)
    return None


def _volver_a_vender(request):
    params = {}
    consulta = _consulta(request)
    categoria = _categoria_id(request)
    if consulta:
        params["q"] = consulta
    if categoria:
        params["categoria"] = categoria
    destino = reverse("ventas:vender")
    if params:
        destino = f"{destino}?{urlencode(params)}"
    return redirect(destino)


def _catalogo(consulta, categoria_id):
    productos = (
        con_stock()
        .filter(estado=Producto.ACTIVO)
        .select_related("categoria")
        .order_by("categoria__nombre", "nombre")
    )
    if consulta:
        productos = productos.filter(Q(nombre__icontains=consulta) | Q(barcode__icontains=consulta))
    if categoria_id:
        productos = productos.filter(categoria_id=categoria_id)
    grupos = []
    actual = None
    for producto in productos:
        if actual is None or actual["categoria"].pk != producto.categoria_id:
            actual = {"categoria": producto.categoria, "productos": []}
            grupos.append(actual)
        actual["productos"].append(producto)
    categorias = Categoria.objects.order_by("nombre")
    return grupos, categorias


class VenderView(PermisoRequeridoMixin, View):
    permission_required = "ventas.registrar_venta"

    def get(self, request):
        return self._render(request, ConfirmarVentaForm())

    def _render(self, request, confirmar_form):
        lineas = _resolver(leer(request.session))
        bruto = sum((linea["subtotal"] or 0 for linea in lineas), Decimal("0"))
        consulta = _consulta(request)
        categoria_id = _categoria_id(request)
        grupos, categorias = _catalogo(consulta, categoria_id)
        en_ticket = {linea["barcode"]: linea["cantidad"] for linea in lineas}
        for grupo in grupos:
            for producto in grupo["productos"]:
                producto.en_ticket = en_ticket.get(producto.barcode)
        inicio = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
        hoy = Venta.objects.filter(
            caja__usuario=request.user,
            estado=Venta.REGISTRADA,
            fecha__gte=inicio,
        ).aggregate(total=Sum("total"), n=Count("id"))
        piezas = sum((linea["cantidad"] for linea in lineas), Decimal("0"))
        comprobante = _comprobante(request)
        return render(
            request,
            "ventas/vender.html",
            {
                "caja": caja_para_cobrar(request.user),
                "confirmar_form": confirmar_form,
                "lineas": lineas,
                "bruto": dinero(bruto),
                "grupos": grupos,
                "categorias": categorias,
                "consulta": consulta,
                "categoria_activa": categoria_id,
                "ventas_hoy": dinero(hoy["total"] or 0),
                "n_ventas": hoy["n"] or 0,
                "piezas": piezas,
                "comprobante": comprobante,
            },
        )


class AgregarLineaView(PermisoRequeridoMixin, FormView):
    permission_required = "ventas.registrar_venta"
    form_class = LineaForm

    def form_valid(self, form):
        if caja_para_cobrar(self.request.user) is None:
            return _sin_caja(self.request)
        barcode = form.cleaned_data["barcode"]
        producto = Producto.objects.filter(barcode=barcode, estado=Producto.ACTIVO).first()
        if producto is None:
            messages.error(self.request, f"No existe un producto activo con el código {barcode}.")
            return redirect("ventas:vender")
        agregar(self.request.session, barcode, form.cleaned_data["cantidad"])
        return _volver_a_vender(self.request)

    def form_invalid(self, form):
        messages.error(self.request, "Revisa el código y la cantidad.")
        return _volver_a_vender(self.request)


class RestarLineaView(PermisoRequeridoMixin, View):
    permission_required = "ventas.registrar_venta"

    def post(self, request):
        restar(request.session, request.POST.get("barcode", ""))
        return _volver_a_vender(request)


class VaciarCarritoView(PermisoRequeridoMixin, View):
    permission_required = "ventas.registrar_venta"

    def post(self, request):
        vaciar(request.session)
        return _volver_a_vender(request)


class QuitarLineaView(PermisoRequeridoMixin, View):
    permission_required = "ventas.registrar_venta"

    def post(self, request):
        quitar(request.session, request.POST.get("barcode", ""))
        return _volver_a_vender(request)


class ConfirmarVentaView(PermisoRequeridoMixin, FormView):
    permission_required = "ventas.registrar_venta"
    form_class = ConfirmarVentaForm

    def form_valid(self, form):
        caja = caja_para_cobrar(self.request.user)
        if caja is None:
            return _sin_caja(self.request)
        lineas = leer(self.request.session)
        try:
            venta = registrar_venta(
                caja=caja,
                lineas=lineas,
                monto_recibido=form.cleaned_data["monto_recibido"],
                descuento=form.cleaned_data["descuento"] or 0,
            )
        except ValidationError as exc:
            messages.error(self.request, mensaje_error(exc))
            return _volver_a_vender(self.request)
        vaciar(self.request.session)
        return redirect(f"{reverse('ventas:vender')}?comprobante={venta.pk}")

    def form_invalid(self, form):
        messages.error(self.request, "Revisa el monto recibido y el descuento.")
        return _volver_a_vender(self.request)


def _venta_visible(request, pk):
    ventas = Venta.objects.select_related("caja__usuario", "persona").prefetch_related(
        "detalles__lote__producto"
    )
    if not request.user.es_admin:
        ventas = ventas.filter(caja__usuario=request.user)
    return get_object_or_404(ventas, pk=pk)


def _datos_local():
    return {item.clave: item.valor for item in Configuracion.objects.all()}


def _lineas_ticket(venta):
    grupos = {}
    orden = []
    for detalle in venta.detalles.all():
        nombre = detalle.lote.producto.nombre
        if nombre not in grupos:
            grupos[nombre] = {"nombre": nombre, "cantidad": Decimal("0"), "total": Decimal("0")}
            orden.append(nombre)
        grupos[nombre]["cantidad"] += detalle.cantidad
        grupos[nombre]["total"] += detalle.subtotal
    lineas = []
    for nombre in orden:
        item = grupos[nombre]
        item["cantidad"] = cantidad(item["cantidad"])
        item["total"] = dinero(item["total"])
        item["precio"] = dinero(item["total"] / item["cantidad"]) if item["cantidad"] else dinero(0)
        lineas.append(item)
    return lineas


def _comprobante(request):
    valor = request.GET.get("comprobante", "")
    if not str(valor).isdigit():
        return None
    try:
        venta = _venta_visible(request, int(valor))
    except Http404:
        return None
    venta.lineas_ticket = _lineas_ticket(venta)
    venta.piezas_ticket = cantidad(sum((linea["cantidad"] for linea in venta.lineas_ticket), Decimal("0")))
    return venta


class TicketView(PermisoRequeridoMixin, View):
    permission_required = "ventas.registrar_venta"

    def get(self, request, pk):
        venta = _venta_visible(request, pk)
        lineas = _lineas_ticket(venta)
        return render(
            request,
            "ventas/ticket.html",
            {
                "venta": venta,
                "datos": _datos_local(),
                "lineas": lineas,
                "piezas": cantidad(sum((linea["cantidad"] for linea in lineas), Decimal("0"))),
            },
        )


class ComprobantePdfView(PermisoRequeridoMixin, View):
    permission_required = "ventas.registrar_venta"

    def get(self, request, pk):
        from django.http import HttpResponse

        from ventas.comprobante_pdf import construir_pdf

        venta = _venta_visible(request, pk)
        lineas = _lineas_ticket(venta)
        piezas = cantidad(sum((linea["cantidad"] for linea in lineas), Decimal("0")))
        contenido = construir_pdf(venta, _datos_local(), lineas, piezas)
        respuesta = HttpResponse(contenido, content_type="application/pdf")
        respuesta["Content-Disposition"] = f'attachment; filename="comprobante-{venta.pk}.pdf"'
        return respuesta


class AnularVentaView(PermisoRequeridoMixin, View):
    permission_required = "ventas.anular_venta"

    def post(self, request, pk):
        venta = get_object_or_404(Venta, pk=pk)
        try:
            anular_venta(venta=venta)
        except ValidationError as exc:
            messages.error(request, mensaje_error(exc))
        else:
            messages.success(request, "Venta anulada. El stock volvió al lote.")
        return redirect("ventas:ticket", pk=pk)


class MargenView(PermisoRequeridoMixin, View):
    permission_required = "ventas.ver_margen"

    def get(self, request):
        margen = ExpressionWrapper(
            (F("precio_historico") - F("costo_historico")) * F("cantidad"),
            output_field=DecimalField(max_digits=14, decimal_places=2),
        )
        filas = (
            DetalleVenta.objects.filter(venta__estado=Venta.REGISTRADA)
            .values("lote__producto__nombre")
            .annotate(unidades=Sum("cantidad"), margen=Sum(margen))
            .order_by("-margen")
        )
        pagina = paginar(request, filas)
        return render(request, "ventas/margen.html", {"filas": pagina, "pagina": pagina})


class VentasListView(PermisoRequeridoMixin, View):
    permission_required = "ventas.view_venta"

    def get(self, request):
        pagina = paginar(
            request,
            Venta.objects.select_related("caja__usuario", "persona").order_by("-fecha"),
        )
        return render(request, "ventas/lista.html", {"filas": pagina, "pagina": pagina})


class DetallesListView(PermisoRequeridoMixin, View):
    permission_required = "ventas.view_detalleventa"

    def get(self, request):
        pagina = paginar(
            request,
            DetalleVenta.objects.select_related("lote__producto", "venta").order_by("-venta__fecha", "-id"),
        )
        return render(request, "ventas/detalles.html", {"filas": pagina, "pagina": pagina})
