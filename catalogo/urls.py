from django.urls import path

from catalogo.views import (
    CategoriaCrearView,
    CategoriaEditarView,
    CategoriasView,
    ProductoCrearView,
    ProductoEditarView,
    ProductosView,
)

app_name = "catalogo"

urlpatterns = [
    path("categorias/", CategoriasView.as_view(), name="categorias"),
    path("categorias/nueva/", CategoriaCrearView.as_view(), name="categoria_nueva"),
    path("categorias/<int:pk>/", CategoriaEditarView.as_view(), name="categoria_editar"),
    path("productos/", ProductosView.as_view(), name="productos"),
    path("productos/nuevo/", ProductoCrearView.as_view(), name="producto_nuevo"),
    path("productos/<int:pk>/", ProductoEditarView.as_view(), name="producto_editar"),
]
