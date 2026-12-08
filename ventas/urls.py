from django.urls import path

from ventas.views import (
    AgregarLineaView,
    AnularVentaView,
    ComprobantePdfView,
    ConfirmarVentaView,
    DetallesListView,
    MargenView,
    VentasListView,
    QuitarLineaView,
    RestarLineaView,
    TicketView,
    VaciarCarritoView,
    VenderView,
)

app_name = "ventas"

urlpatterns = [
    path("", VenderView.as_view(), name="vender"),
    path("agregar/", AgregarLineaView.as_view(), name="agregar"),
    path("restar/", RestarLineaView.as_view(), name="restar"),
    path("vaciar/", VaciarCarritoView.as_view(), name="vaciar"),
    path("quitar/", QuitarLineaView.as_view(), name="quitar"),
    path("confirmar/", ConfirmarVentaView.as_view(), name="confirmar"),
    path("ticket/<int:pk>/", TicketView.as_view(), name="ticket"),
    path("ticket/<int:pk>/pdf/", ComprobantePdfView.as_view(), name="pdf"),
    path("ticket/<int:pk>/anular/", AnularVentaView.as_view(), name="anular"),
    path("margen/", MargenView.as_view(), name="margen"),
    path("lista/", VentasListView.as_view(), name="lista"),
    path("detalles/", DetallesListView.as_view(), name="detalles"),
]
