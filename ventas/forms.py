from decimal import Decimal

from django import forms


class LineaForm(forms.Form):
    barcode = forms.CharField(label="Código de barras", max_length=32)
    cantidad = forms.DecimalField(
        label="Cantidad",
        min_value=Decimal("0.001"),
        decimal_places=3,
        max_digits=12,
        initial=1,
    )

    def clean_barcode(self):
        return self.cleaned_data["barcode"].strip()


class ConfirmarVentaForm(forms.Form):
    monto_recibido = forms.DecimalField(
        label="Monto recibido",
        min_value=0,
        decimal_places=2,
        max_digits=12,
        localize=True,
    )
    descuento = forms.DecimalField(
        label="Descuento",
        min_value=0,
        decimal_places=2,
        max_digits=12,
        initial=0,
        required=False,
        localize=True,
    )

    def clean_descuento(self):
        return self.cleaned_data["descuento"] or Decimal("0")
