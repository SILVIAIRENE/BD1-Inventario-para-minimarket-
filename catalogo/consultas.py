from django.db.models import DecimalField, F, Sum, Value
from django.db.models.functions import Coalesce

from catalogo.models import Producto


def con_stock():
    return Producto.objects.annotate(
        stock=Coalesce(
            Sum("lotes__cant_actual"),
            Value(0),
            output_field=DecimalField(max_digits=12, decimal_places=3),
        )
    )


def stock_bajo():
    return (
        con_stock()
        .filter(estado=Producto.ACTIVO, stock__lte=F("stock_min"))
        .order_by("nombre")
    )
