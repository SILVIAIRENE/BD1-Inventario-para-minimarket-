from django.urls import path

from compras.views import CompraCrearView, CompraDetalleView, ComprasView

app_name = "compras"

urlpatterns = [
    path("", ComprasView.as_view(), name="lista"),
    path("nueva/", CompraCrearView.as_view(), name="nueva"),
    path("<int:pk>/", CompraDetalleView.as_view(), name="detalle"),
]
