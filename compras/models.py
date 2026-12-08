from django.conf import settings
from django.db import models

from catalogo.models import Producto
from inventario.models import Lote
from personas.models import Persona


class Compra(models.Model):
    proveedor = models.ForeignKey(
        Persona,
        on_delete=models.PROTECT,
        related_name="compras",
        db_column="id_persona",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="compras",
        db_column="id_usuario",
    )
    caja = models.ForeignKey(
        "caja.Caja",
        on_delete=models.PROTECT,
        related_name="compras",
        db_column="id_caja",
        null=True,
        blank=True,
    )
    fecha = models.DateTimeField()
    total = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "compra"
        verbose_name = "compra"
        verbose_name_plural = "compras"
        ordering = ["-fecha"]
        constraints = [
            models.CheckConstraint(condition=models.Q(total__gte=0), name="compra_total_no_negativo"),
        ]

    def __str__(self):
        return f"Compra {self.pk}"


class DetalleCompra(models.Model):
    compra = models.ForeignKey(
        Compra,
        on_delete=models.PROTECT,
        related_name="detalles",
        db_column="id_compra",
    )
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="compras",
        db_column="id_producto",
    )
    lote = models.ForeignKey(
        Lote,
        on_delete=models.PROTECT,
        related_name="compra",
        db_column="id_lote",
    )
    cantidad = models.DecimalField(max_digits=12, decimal_places=3)
    costo_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "detalle_compra"
        verbose_name = "detalle de compra"
        verbose_name_plural = "detalles de compra"
        constraints = [
            models.CheckConstraint(condition=models.Q(cantidad__gt=0), name="detalle_compra_cantidad_positiva"),
            models.CheckConstraint(
                condition=models.Q(costo_unitario__gte=0),
                name="detalle_compra_costo_no_negativo",
            ),
        ]

    def __str__(self):
        return f"{self.compra_id} · {self.producto}"
