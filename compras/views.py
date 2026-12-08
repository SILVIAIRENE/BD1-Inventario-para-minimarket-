from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from compras.forms import CompraForm, LineasCompraFormSet
from compras.models import Compra
from compras.services import registrar_compra
from nucleo import mensaje_error, paginar
from personas.models import Persona
from usuarios.mixins import PermisoRequeridoMixin


def _compras(request):
    compras = Compra.objects.select_related("proveedor", "usuario").annotate(lineas=Count("detalles"))
    texto = request.GET.get("q", "").strip()
    proveedor = request.GET.get("proveedor", "").strip()
    desde = request.GET.get("desde", "").strip()
    hasta = request.GET.get("hasta", "").strip()
    if texto:
        compras = compras.filter(
            Q(proveedor__empresa__icontains=texto) | Q(proveedor__nombre__icontains=texto)
        )
    if proveedor.isdigit():
        compras = compras.filter(proveedor_id=int(proveedor))
    if desde:
        compras = compras.filter(fecha__date__gte=desde)
    if hasta:
        compras = compras.filter(fecha__date__lte=hasta)
    return compras.order_by("-fecha")


class ComprasView(PermisoRequeridoMixin, View):
    permission_required = "compras.view_compra"

    def get(self, request):
        compras = _compras(request)
        resumen = compras.aggregate(invertido=Sum("total"), operaciones=Count("id"))
        principal = (
            compras.values("proveedor__empresa", "proveedor__nombre")
            .annotate(acumulado=Sum("total"))
            .order_by("-acumulado")
            .first()
        )
        pagina = paginar(request, compras)
        return render(
            request,
            "compras/lista.html",
            {
                "filas": pagina,
                "pagina": pagina,
                "invertido": resumen["invertido"] or 0,
                "operaciones": resumen["operaciones"] or 0,
                "principal": principal,
                "proveedores": Persona.objects.filter(tipo_persona=Persona.PROVEEDOR).order_by("empresa", "nombre"),
                "consulta": request.GET.get("q", ""),
                "proveedor": request.GET.get("proveedor", ""),
                "desde": request.GET.get("desde", ""),
                "hasta": request.GET.get("hasta", ""),
            },
        )


class CompraDetalleView(PermisoRequeridoMixin, View):
    permission_required = "compras.view_compra"

    def get(self, request, pk):
        compra = get_object_or_404(
            Compra.objects.select_related("proveedor", "usuario", "caja__usuario").prefetch_related("detalles__producto"),
            pk=pk,
        )
        return render(request, "compras/detalle.html", {"compra": compra})


class CompraCrearView(PermisoRequeridoMixin, View):
    permission_required = "compras.add_compra"

    def get(self, request):
        return render(
            request,
            "compras/form.html",
            {"form": CompraForm(), "formset": LineasCompraFormSet()},
        )

    def post(self, request):
        form = CompraForm(request.POST)
        formset = LineasCompraFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            lineas = [
                {
                    "producto": linea["producto"],
                    "cantidad": linea["cantidad"],
                    "costo": linea["costo"],
                    "vencimiento": linea.get("vencimiento"),
                }
                for linea in formset.cleaned_data
                if linea and linea.get("producto")
            ]
            try:
                compra = registrar_compra(
                    proveedor=form.cleaned_data["proveedor"],
                    usuario=request.user,
                    lineas=lineas,
                    caja=form.cleaned_data.get("caja"),
                )
            except ValidationError as exc:
                messages.error(request, mensaje_error(exc))
            else:
                if compra.caja_id:
                    messages.success(
                        request,
                        f"Compra {compra.pk} registrada. El stock entró y Bs {compra.total} salieron de la caja de {compra.caja.usuario}.",
                    )
                else:
                    messages.success(request, f"Compra {compra.pk} registrada. El stock ya entró al lote.")
                return redirect("compras:detalle", pk=compra.pk)
        return render(request, "compras/form.html", {"form": form, "formset": formset})
