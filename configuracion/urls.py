from django.urls import path

from configuracion.views import (
    ConfiguracionCreateView,
    ConfiguracionListView,
    ConfiguracionUpdateView,
)

app_name = "configuracion"

urlpatterns = [
    path("", ConfiguracionListView.as_view(), name="lista"),
    path("nueva/", ConfiguracionCreateView.as_view(), name="nueva"),
    path("<int:pk>/", ConfiguracionUpdateView.as_view(), name="editar"),
]
