from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from configuracion.forms import ConfiguracionForm
from configuracion.models import Configuracion
from nucleo import paginar
from usuarios.mixins import PermisoRequeridoMixin


class ConfiguracionListView(PermisoRequeridoMixin, ListView):
    permission_required = "configuracion.view_configuracion"
    model = Configuracion
    template_name = "configuracion/lista.html"
    context_object_name = "parametros"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        pagina = paginar(self.request, self.get_queryset())
        context["pagina"] = pagina
        context["parametros"] = pagina
        return context


class ConfiguracionCreateView(PermisoRequeridoMixin, CreateView):
    permission_required = "configuracion.add_configuracion"
    model = Configuracion
    form_class = ConfiguracionForm
    template_name = "configuracion/form.html"
    success_url = reverse_lazy("configuracion:lista")

    def form_valid(self, form):
        messages.success(self.request, "Parámetro guardado.")
        return super().form_valid(form)


class ConfiguracionUpdateView(PermisoRequeridoMixin, UpdateView):
    permission_required = "configuracion.change_configuracion"
    model = Configuracion
    form_class = ConfiguracionForm
    template_name = "configuracion/form.html"
    success_url = reverse_lazy("configuracion:lista")

    def form_valid(self, form):
        messages.success(self.request, "Parámetro actualizado.")
        return super().form_valid(form)
