from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View
from django.views.generic import FormView

from caja.forms import AbrirCajaForm, CerrarCajaForm
from caja.models import Caja, Gasto
from caja.services import (
    abrir_caja,
    caja_abierta,
    cerrar_caja,
    efectivo_esperado,
)
from nucleo import mensaje_error, paginar
from usuarios.mixins import PermisoRequeridoMixin


class AbrirCajaView(PermisoRequeridoMixin, FormView):
    permission_required = "caja.abrir_caja"
    form_class = AbrirCajaForm
    template_name = "caja/abrir.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and caja_abierta(request.user):
            messages.info(request, "Ya tienes una caja abierta.")
            return redirect("caja:actual")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        try:
            abrir_caja(usuario=self.request.user, cash_in=form.cleaned_data["cash_in"])
        except ValidationError as exc:
            form.add_error(None, mensaje_error(exc))
            return self.form_invalid(form)
        messages.success(self.request, "Caja abierta.")
        return redirect("caja:actual")


class CajaActualView(PermisoRequeridoMixin, View):
    permission_required = "caja.abrir_caja"

    def get(self, request):
        caja = caja_abierta(request.user)
        if caja is None:
            return redirect("caja:abrir")
        return render(
            request,
            "caja/actual.html",
            {
                "caja": caja,
                "esperado": efectivo_esperado(caja),
                "ventas": paginar(request, caja.ventas.all(), "ventas"),
            },
        )


class CerrarCajaView(PermisoRequeridoMixin, FormView):
    permission_required = "caja.cerrar_caja"
    form_class = CerrarCajaForm
    template_name = "caja/cerrar.html"

    def caja_objetivo(self):
        pk = self.kwargs.get("pk")
        if pk and self.request.user.es_admin:
            return get_object_or_404(Caja, pk=pk, estado=Caja.ABIERTA)
        return get_object_or_404(Caja, usuario=self.request.user, estado=Caja.ABIERTA)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        caja = self.caja_objetivo()
        context["caja"] = caja
        context["esperado"] = efectivo_esperado(caja)
        return context

    def form_valid(self, form):
        caja = self.caja_objetivo()
        try:
            cerrada = cerrar_caja(caja=caja, monto_contado=form.cleaned_data["monto_contado"])
        except ValidationError as exc:
            form.add_error(None, mensaje_error(exc))
            return self.form_invalid(form)
        messages.success(
            self.request,
            f"Caja cerrada. Diferencia: {cerrada.diferencia}.",
        )
        return redirect("usuarios:panel")


class GastosListView(PermisoRequeridoMixin, View):
    permission_required = "caja.view_gasto"

    def get(self, request):
        pagina = paginar(
            request,
            Gasto.objects.select_related("caja__usuario").order_by("-fecha"),
        )
        return render(request, "caja/gastos.html", {"filas": pagina, "pagina": pagina})


class CierresView(PermisoRequeridoMixin, View):
    permission_required = "caja.ver_cierres"

    def get(self, request):
        cajas = paginar(request, Caja.objects.select_related("usuario").all())
        return render(request, "caja/cierres.html", {"cajas": cajas, "pagina": cajas})
