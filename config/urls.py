from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("usuarios.urls")),
    path("caja/", include("caja.urls")),
    path("catalogo/", include("catalogo.urls")),
    path("personas/", include("personas.urls")),
    path("compras/", include("compras.urls")),
    path("ventas/", include("ventas.urls")),
    path("configuracion/", include("configuracion.urls")),
    path("stock/", include("inventario.urls")),
]
