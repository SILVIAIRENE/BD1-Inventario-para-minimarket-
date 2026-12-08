from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from catalogo.models import Producto
from inventario.models import Lote


class AjusteStockForm(forms.Form):
    lote = forms.IntegerField()
    cant_actual = forms.DecimalField(
        label="Cantidad actual",
        min_value=0,
        decimal_places=3,
        max_digits=12,
    )


class EntradaForm(forms.Form):
    producto = forms.ModelChoiceField(
        label="Producto",
        queryset=Producto.objects.filter(estado=Producto.ACTIVO).order_by("nombre"),
    )
    codigo_lote = forms.CharField(label="Código de lote", max_length=40)
    fecha_vencimiento = forms.DateField(
        label="Vencimiento",
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    costo_unitario = forms.DecimalField(
        label="Costo unitario",
        min_value=0,
        decimal_places=2,
        max_digits=12,
    )
    cantidad = forms.DecimalField(
        label="Cantidad",
        min_value=Decimal("0.001"),
        decimal_places=3,
        max_digits=12,
    )

    def clean(self):
        limpio = super().clean()
        producto = limpio.get("producto")
        codigo = (limpio.get("codigo_lote") or "").strip()
        limpio["codigo_lote"] = codigo
        if producto and codigo and Lote.objects.filter(producto=producto, codigo_lote=codigo).exists():
            raise ValidationError("Ese código de lote ya existe para este producto.")
        return limpio
