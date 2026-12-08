from django.urls import path
from django.views.generic import RedirectView

from personas.views import (
    ProveedorCrearView,
    ProveedorEditarView,
    ProveedorEstadoView,
    ProveedoresView,
)

app_name = "personas"

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="personas:proveedores"), name="inicio"),
    path("proveedores/", ProveedoresView.as_view(), name="proveedores"),
    path("proveedores/nuevo/", ProveedorCrearView.as_view(), name="proveedor_nuevo"),
    path("proveedores/<int:pk>/", ProveedorEditarView.as_view(), name="proveedor_editar"),
    path("proveedores/<int:pk>/estado/", ProveedorEstadoView.as_view(), name="proveedor_estado"),
]
