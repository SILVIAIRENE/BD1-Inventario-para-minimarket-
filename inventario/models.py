from datetime import timedelta

from django.db import models
from django.db.models import F
from django.utils import timezone

from catalogo.models import Producto


class LoteQuerySet(models.QuerySet):
    def con_stock(self):
        return self.filter(cant_actual__gt=0)

    def fefo(self):
        return self.order_by(F("fecha_vencimiento").asc(nulls_last=True), "id")

    def por_vencer(self, dias=7):
        limite = timezone.localdate() + timedelta(days=dias)
        return self.filter(
            cant_actual__gt=0,
            fecha_vencimiento__isnull=False,
            fecha_vencimiento__lte=limite,
        ).order_by("fecha_vencimiento")


class Lote(models.Model):
    producto = models.ForeignKey(
        Producto,
        on_delete=models.PROTECT,
        related_name="lotes",
        db_column="id_producto",
    )
    codigo_lote = models.CharField("código de lote", max_length=40)
    fecha_vencimiento = models.DateField("fecha de vencimiento", null=True, blank=True)
    costo_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    cant_inicial = models.DecimalField("cantidad inicial", max_digits=12, decimal_places=3)
    cant_actual = models.DecimalField("cantidad actual", max_digits=12, decimal_places=3)

    objects = LoteQuerySet.as_manager()

    class Meta:
        db_table = "lote"
        verbose_name = "lote"
        verbose_name_plural = "lotes"
        constraints = [
            models.UniqueConstraint(
                fields=["producto", "codigo_lote"],
                name="lote_codigo_unico_por_producto",
            ),
            models.CheckConstraint(
                condition=models.Q(cant_actual__gte=0),
                name="lote_cant_actual_no_negativa",
            ),
            models.CheckConstraint(
                condition=models.Q(cant_inicial__gte=0),
                name="lote_cant_inicial_no_negativa",
            ),
        ]

    def __str__(self):
        return f"{self.producto.nombre} · {self.codigo_lote}"
