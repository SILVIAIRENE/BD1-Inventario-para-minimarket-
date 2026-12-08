from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import FormView

from inventario.forms import AjusteStockForm, EntradaForm
from inventario.models import Lote
from nucleo import cantidad, dinero, mensaje_error, paginar
from usuarios.mixins import PermisoRequeridoMixin


class StockView(PermisoRequeridoMixin, View):
    permission_required = "inventario.view_lote"

    def get(self, request):
        return render(request, "inventario/stock.html", self._contexto(request))

    def post(self, request):
        if not request.user.has_perm("inventario.change_lote"):
            raise PermissionDenied
        form = AjusteStockForm(request.POST)
        if not form.is_valid():
            messages.error(request, "La cantidad tiene que ser cero o mayor.")
            return redirect("inventario:stock")
        lote = get_object_or_404(Lote, pk=form.cleaned_data["lote"])
        lote.cant_actual = cantidad(form.cleaned_data["cant_actual"])
        lote.save(update_fields=["cant_actual"])
        messages.success(request, f"Stock de {lote.producto.nombre} actualizado.")
        return redirect("inventario:stock")

    def _contexto(self, request):
        lotes = paginar(
            request,
            Lote.objects.select_related("producto").order_by("producto__nombre", "codigo_lote"),
        )
        return {"lotes": lotes, "pagina": lotes}


class EntradaView(PermisoRequeridoMixin, FormView):
    permission_required = "inventario.add_lote"
    form_class = EntradaForm
    template_name = "inventario/entrada.html"

    def form_valid(self, form):
        datos = form.cleaned_data
        cant = cantidad(datos["cantidad"])
        try:
            Lote.objects.create(
                producto=datos["producto"],
                codigo_lote=datos["codigo_lote"],
                fecha_vencimiento=datos["fecha_vencimiento"],
                costo_unitario=dinero(datos["costo_unitario"]),
                cant_inicial=cant,
                cant_actual=cant,
            )
        except Exception as exc:
            form.add_error(None, mensaje_error(exc))
            return self.form_invalid(form)
        messages.success(self.request, f"Entrada de {datos['producto'].nombre} anotada.")
        return redirect("inventario:stock")
