from django.urls import path

from usuarios.views import (
    EntrarView,
    PanelView,
    SalirView,
    UsuarioCreateView,
    UsuarioEditarView,
    UsuarioListView,
)

app_name = "usuarios"

urlpatterns = [
    path("", PanelView.as_view(), name="panel"),
    path("entrar/", EntrarView.as_view(), name="login"),
    path("salir/", SalirView.as_view(), name="logout"),
    path("usuarios/", UsuarioListView.as_view(), name="lista"),
    path("usuarios/nuevo/", UsuarioCreateView.as_view(), name="nuevo"),
    path("usuarios/<int:pk>/", UsuarioEditarView.as_view(), name="editar"),
]
