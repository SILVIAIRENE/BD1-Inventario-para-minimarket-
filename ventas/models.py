from django.db import models

from caja.models import Caja
from inventario.models import Lote
from personas.models import Persona


class Venta(models.Model):
    REGISTRADA = "registrada"
    ANULADA = "anulada"
    ESTADOS = [
        (REGISTRADA, "Registrada"),
        (ANULADA, "Anulada"),
    ]

    caja = models.ForeignKey(
        Caja,
        on_delete=models.PROTECT,
        related_name="ventas",
        db_column="id_caja",
    )
    persona = models.ForeignKey(
        Persona,
        on_delete=models.PROTECT,
        related_name="ventas",
        db_column="id_persona",
        null=True,
        blank=True,
    )
    total = models.DecimalField(max_digits=12, decimal_places=2)
    monto_recibido = models.DecimalField("monto recibido", max_digits=12, decimal_places=2)
    descuento = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    fecha = models.DateTimeField()
    estado = models.CharField(max_length=12, choices=ESTADOS, default=REGISTRADA)

    class Meta:
        db_table = "venta"
        verbose_name = "venta"
        verbose_name_plural = "ventas"
        ordering = ["-fecha"]
        permissions = [
            ("registrar_venta", "Puede cobrar"),
            ("anular_venta", "Puede anular una venta"),
            ("ver_margen", "Puede ver costos y margen"),
        ]
        constraints = [
            models.CheckConstraint(condition=models.Q(total__gte=0), name="venta_total_no_negativo"),
            models.CheckConstraint(
                condition=models.Q(descuento__gte=0),
                name="venta_descuento_no_negativo",
            ),
            models.CheckConstraint(
                condition=models.Q(monto_recibido__gte=0),
                name="venta_monto_recibido_no_negativo",
            ),
        ]

    def __str__(self):
        return f"Venta {self.pk}"

    @property
    def vuelto(self):
        return self.monto_recibido - self.total


class DetalleVenta(models.Model):
    venta = models.ForeignKey(
        Venta,
        on_delete=models.PROTECT,
        related_name="detalles",
        db_column="id_venta",
    )
    lote = models.ForeignKey(
        Lote,
        on_delete=models.PROTECT,
        related_name="detalles",
        db_column="id_lote",
    )
    cantidad = models.DecimalField(max_digits=12, decimal_places=3)
    precio_historico = models.DecimalField("precio histórico", max_digits=12, decimal_places=2)
    costo_historico = models.DecimalField("costo histórico", max_digits=12, decimal_places=2)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "detalle_venta"
        verbose_name = "detalle de venta"
        verbose_name_plural = "detalles de venta"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cantidad__gt=0),
                name="detalle_cantidad_positiva",
            ),
        ]

    def __str__(self):
        return f"{self.venta_id} · {self.lote}"

    @property
    def margen(self):
        return (self.precio_historico - self.costo_historico) * self.cantidad
