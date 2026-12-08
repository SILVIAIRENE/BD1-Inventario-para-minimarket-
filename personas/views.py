from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView, View

from nucleo import paginar
from personas.forms import ProveedorForm
from personas.models import Persona
from usuarios.mixins import PermisoRequeridoMixin


class ProveedoresView(PermisoRequeridoMixin, View):
    permission_required = "personas.view_persona"

    def get(self, request):
        personas = Persona.objects.filter(tipo_persona=Persona.PROVEEDOR)
        texto = request.GET.get("q", "").strip()
        estado = request.GET.get("estado", "").strip()
        if texto:
            personas = personas.filter(
                Q(empresa__icontains=texto)
                | Q(nombre__icontains=texto)
                | Q(telefono__icontains=texto)
                | Q(descripcion__icontains=texto)
            )
        if estado in (Persona.ACTIVO, Persona.INACTIVO):
            personas = personas.filter(estado=estado)
        pagina = paginar(request, personas.order_by("empresa", "nombre"))
        activos = Persona.objects.filter(tipo_persona=Persona.PROVEEDOR, estado=Persona.ACTIVO).count()
        total = Persona.objects.filter(tipo_persona=Persona.PROVEEDOR).count()
        return render(
            request,
            "personas/proveedores.html",
            {
                "filas": pagina,
                "pagina": pagina,
                "consulta": texto,
                "estado": estado,
                "activos": activos,
                "inactivos": total - activos,
            },
        )


class ProveedorCrearView(PermisoRequeridoMixin, CreateView):
    permission_required = "personas.add_persona"
    model = Persona
    form_class = ProveedorForm
    template_name = "personas/proveedor_form.html"
    success_url = reverse_lazy("personas:proveedores")

    def form_valid(self, form):
        messages.success(self.request, "Proveedor guardado.")
        return super().form_valid(form)


class ProveedorEditarView(PermisoRequeridoMixin, UpdateView):
    permission_required = "personas.change_persona"
    model = Persona
    form_class = ProveedorForm
    template_name = "personas/proveedor_form.html"
    success_url = reverse_lazy("personas:proveedores")

    def get_queryset(self):
        return Persona.objects.filter(tipo_persona=Persona.PROVEEDOR)

    def form_valid(self, form):
        messages.success(self.request, "Proveedor actualizado.")
        return super().form_valid(form)


class ProveedorEstadoView(PermisoRequeridoMixin, View):
    permission_required = "personas.change_persona"

    def post(self, request, pk):
        proveedor = get_object_or_404(Persona, pk=pk, tipo_persona=Persona.PROVEEDOR)
        proveedor.estado = Persona.INACTIVO if proveedor.estado == Persona.ACTIVO else Persona.ACTIVO
        proveedor.save(update_fields=["estado"])
        messages.success(request, f"{proveedor.empresa or proveedor.nombre} quedó {proveedor.get_estado_display().lower()}.")
        return redirect("personas:proveedores")
