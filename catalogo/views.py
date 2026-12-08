from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView, View
from django.shortcuts import render

from catalogo.forms import CategoriaForm, ProductoForm
from catalogo.models import Categoria, Producto
from nucleo import paginar
from usuarios.mixins import PermisoRequeridoMixin


class _Lista(PermisoRequeridoMixin, View):
    def get(self, request):
        pagina = paginar(request, self.consulta())
        return render(request, self.template_name, {"filas": pagina, "pagina": pagina})


class CategoriasView(_Lista):
    permission_required = "catalogo.view_categoria"
    template_name = "catalogo/categorias.html"

    def consulta(self):
        return Categoria.objects.order_by("nombre")


class CategoriaCrearView(PermisoRequeridoMixin, CreateView):
    permission_required = "catalogo.add_categoria"
    model = Categoria
    form_class = CategoriaForm
    template_name = "catalogo/categoria_form.html"
    success_url = reverse_lazy("catalogo:categorias")

    def form_valid(self, form):
        messages.success(self.request, "Categoría guardada.")
        return super().form_valid(form)


class CategoriaEditarView(PermisoRequeridoMixin, UpdateView):
    permission_required = "catalogo.change_categoria"
    model = Categoria
    form_class = CategoriaForm
    template_name = "catalogo/categoria_form.html"
    success_url = reverse_lazy("catalogo:categorias")

    def form_valid(self, form):
        messages.success(self.request, "Categoría actualizada.")
        return super().form_valid(form)


class ProductosView(_Lista):
    permission_required = "catalogo.view_producto"
    template_name = "catalogo/productos.html"

    def consulta(self):
        return Producto.objects.select_related("categoria").order_by("nombre")


class ProductoCrearView(PermisoRequeridoMixin, CreateView):
    permission_required = "catalogo.add_producto"
    model = Producto
    form_class = ProductoForm
    template_name = "catalogo/producto_form.html"
    success_url = reverse_lazy("catalogo:productos")

    def form_valid(self, form):
        form.instance.usuario = self.request.user
        messages.success(self.request, "Producto guardado.")
        return super().form_valid(form)


class ProductoEditarView(PermisoRequeridoMixin, UpdateView):
    permission_required = "catalogo.change_producto"
    model = Producto
    form_class = ProductoForm
    template_name = "catalogo/producto_form.html"
    success_url = reverse_lazy("catalogo:productos")

    def form_valid(self, form):
        messages.success(self.request, "Producto actualizado.")
        return super().form_valid(form)
