from django import forms


class AbrirCajaForm(forms.Form):
    cash_in = forms.DecimalField(
        label="Monto base",
        min_value=0,
        decimal_places=2,
        max_digits=12,
    )


class GastoForm(forms.Form):
    descripcion = forms.CharField(label="Motivo", max_length=200)
    monto = forms.DecimalField(
        label="Monto",
        min_value=0.01,
        decimal_places=2,
        max_digits=12,
    )


class CerrarCajaForm(forms.Form):
    monto_contado = forms.DecimalField(
        label="Efectivo contado",
        min_value=0,
        decimal_places=2,
        max_digits=12,
    )
