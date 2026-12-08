from django.urls import path

from inventario.views import EntradaView, StockView

app_name = "inventario"

urlpatterns = [
    path("", StockView.as_view(), name="stock"),
    path("entrada/", EntradaView.as_view(), name="entrada"),
]
