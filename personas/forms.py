from django import forms

from personas.models import Persona


class ProveedorForm(forms.ModelForm):
    class Meta:
        model = Persona
        fields = ("empresa", "nombre", "telefono", "direccion", "descripcion", "estado")
        labels = {
            "empresa": "Proveedor",
            "nombre": "Contacto",
            "telefono": "Teléfono",
            "direccion": "Dirección",
            "descripcion": "Qué trae",
            "estado": "Estado",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["empresa"].required = True
        self.fields["nombre"].required = False

    def clean(self):
        limpio = super().clean()
        if limpio.get("empresa") and not limpio.get("nombre"):
            limpio["nombre"] = limpio["empresa"]
        return limpio

    def save(self, commit=True):
        persona = super().save(commit=False)
        persona.tipo_persona = Persona.PROVEEDOR
        if commit:
            persona.save()
        return persona
