from django import forms

from catalogo.models import Categoria, Producto


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ("nombre", "descripcion")
        labels = {"nombre": "Nombre", "descripcion": "Descripción"}


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = (
            "categoria",
            "barcode",
            "nombre",
            "descripcion",
            "stock_min",
            "precio_costo",
            "precio_venta",
            "unidad",
            "estado",
        )
        labels = {
            "categoria": "Categoría",
            "barcode": "Código",
            "nombre": "Nombre",
            "descripcion": "Descripción",
            "stock_min": "Stock mínimo",
            "precio_costo": "Precio de costo",
            "precio_venta": "Precio de venta",
            "unidad": "Unidad",
            "estado": "Estado",
        }
