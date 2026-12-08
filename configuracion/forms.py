from django import forms

from configuracion.models import Configuracion


class ConfiguracionForm(forms.ModelForm):
    class Meta:
        model = Configuracion
        fields = ("clave", "valor")
        labels = {"clave": "Clave", "valor": "Valor"}
