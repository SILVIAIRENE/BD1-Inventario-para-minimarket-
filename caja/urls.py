from django.urls import path

from caja.views import AbrirCajaView, CajaActualView, CerrarCajaView, CierresView, GastosListView

app_name = "caja"

urlpatterns = [
    path("", CajaActualView.as_view(), name="actual"),
    path("abrir/", AbrirCajaView.as_view(), name="abrir"),
    path("cerrar/", CerrarCajaView.as_view(), name="cerrar"),
    path("cerrar/<int:pk>/", CerrarCajaView.as_view(), name="cerrar_ajena"),
    path("cierres/", CierresView.as_view(), name="cierres"),
    path("gastos/", GastosListView.as_view(), name="gastos"),
]
