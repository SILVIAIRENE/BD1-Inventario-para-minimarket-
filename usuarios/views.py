from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import FormView, TemplateView, UpdateView, View

from caja.services import caja_abierta
from catalogo.consultas import stock_bajo
from inventario.models import Lote
from nucleo import paginar
from usuarios.forms import UsuarioEditarForm, UsuarioForm
from usuarios.models import Usuario
from usuarios.mixins import PermisoRequeridoMixin


class EntrarView(LoginView):
    template_name = "usuarios/login.html"
    redirect_authenticated_user = True


class SalirView(LogoutView):
    next_page = reverse_lazy("usuarios:login")


class PanelView(LoginRequiredMixin, TemplateView):
    template_name = "usuarios/panel.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["caja"] = caja_abierta(self.request.user)
        if self.request.user.has_perm("ventas.ver_margen"):
            context["stock_bajo"] = paginar(self.request, stock_bajo(), "minimo")
            context["por_vencer"] = paginar(
                self.request,
                Lote.objects.por_vencer().select_related("producto"),
                "vence",
            )
        return context


class UsuarioListView(PermisoRequeridoMixin, View):
    permission_required = "usuarios.view_usuario"

    def get(self, request):
        pagina = paginar(request, Usuario.objects.order_by("username"))
        return render(request, "usuarios/lista.html", {"filas": pagina, "pagina": pagina})


class UsuarioCreateView(PermisoRequeridoMixin, FormView):
    permission_required = "usuarios.add_usuario"
    form_class = UsuarioForm
    template_name = "usuarios/usuario_form.html"
    success_url = reverse_lazy("usuarios:lista")

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Usuario creado.")
        return super().form_valid(form)


class UsuarioEditarView(PermisoRequeridoMixin, UpdateView):
    permission_required = "usuarios.change_usuario"
    model = Usuario
    form_class = UsuarioEditarForm
    template_name = "usuarios/usuario_form.html"
    success_url = reverse_lazy("usuarios:lista")

    def form_valid(self, form):
        messages.success(self.request, "Usuario actualizado.")
        return super().form_valid(form)
