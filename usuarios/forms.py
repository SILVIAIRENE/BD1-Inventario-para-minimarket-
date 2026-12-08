from django.contrib.auth.forms import UserCreationForm
from django import forms

from usuarios.models import Usuario


class UsuarioEditarForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = ("username", "first_name", "last_name", "email", "es_admin", "estado")
        labels = {
            "username": "Usuario",
            "first_name": "Nombre",
            "last_name": "Apellido",
            "email": "Correo",
            "es_admin": "Es administrador",
            "estado": "Estado",
        }


class UsuarioForm(UserCreationForm):
    class Meta:
        model = Usuario
        fields = ("username", "first_name", "last_name", "email", "es_admin", "estado")
        labels = {
            "username": "Usuario",
            "first_name": "Nombre",
            "last_name": "Apellido",
            "email": "Correo",
            "es_admin": "Es administrador",
            "estado": "Estado",
        }
