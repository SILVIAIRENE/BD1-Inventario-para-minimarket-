from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError
from django.forms import BaseFormSet, formset_factory

from caja.models import Caja
from catalogo.models import Producto
from personas.models import Persona


class CompraForm(forms.Form):
    proveedor = forms.ModelChoiceField(
        label="Proveedor",
        queryset=Persona.objects.filter(tipo_persona=Persona.PROVEEDOR, estado=Persona.ACTIVO).order_by("empresa", "nombre"),
    )
    pagada_con_caja = forms.BooleanField(
        label="Pagada con la caja abierta",
        required=False,
        help_text="Si el dinero salió de la gaveta, el total baja el efectivo de ese turno.",
    )
    caja = forms.ModelChoiceField(
        label="Turno",
        queryset=Caja.objects.filter(estado=Caja.ABIERTA).select_related("usuario"),
        required=False,
        help_text="Hace falta elegirlo cuando hay más de un turno abierto.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["caja"].label_from_instance = lambda caja: str(caja.usuario)

    def clean(self):
        limpio = super().clean()
        if not limpio.get("pagada_con_caja"):
            limpio["caja"] = None
            return limpio
        abiertas = list(self.fields["caja"].queryset)
        if not abiertas:
            raise ValidationError("Abre una caja antes de pagar la compra con el efectivo del turno.")
        elegida = limpio.get("caja")
        if elegida is None and len(abiertas) == 1:
            limpio["caja"] = abiertas[0]
        elif elegida is None:
            raise ValidationError("Hay más de un turno abierto. Elige de cuál salió el dinero.")
        return limpio


class LineaCompraForm(forms.Form):
    producto = forms.ModelChoiceField(
        label="Producto",
        queryset=Producto.objects.filter(estado=Producto.ACTIVO).order_by("nombre"),
        required=False,
    )
    cantidad = forms.DecimalField(
        label="Cantidad",
        min_value=Decimal("0.001"),
        decimal_places=3,
        max_digits=12,
        required=False,
        localize=True,
    )
    costo = forms.DecimalField(
        label="Costo",
        min_value=0,
        decimal_places=2,
        max_digits=12,
        required=False,
        localize=True,
    )
    vencimiento = forms.DateField(
        label="Vencimiento",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def clean(self):
        limpio = super().clean()
        producto = limpio.get("producto")
        cantidad = limpio.get("cantidad")
        costo = limpio.get("costo")
        if producto or cantidad or costo is not None:
            if not producto or not cantidad or costo is None:
                raise ValidationError("Completa producto, cantidad y costo.")
        return limpio


class LineasCompraBase(BaseFormSet):
    def clean(self):
        super().clean()
        if any(form.errors for form in self.forms):
            return
        if not any(form.cleaned_data.get("producto") for form in self.forms if form.cleaned_data):
            raise ValidationError("La compra necesita al menos un producto.")


LineasCompraFormSet = formset_factory(LineaCompraForm, formset=LineasCompraBase, extra=1)
