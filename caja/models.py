from django.conf import settings
from django.db import models


class Caja(models.Model):
    ABIERTA = "abierta"
    CERRADA = "cerrada"
    ESTADOS = [
        (ABIERTA, "Abierta"),
        (CERRADA, "Cerrada"),
    ]

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="cajas",
        db_column="id_usuario",
    )
    cash_in = models.DecimalField("monto base", max_digits=12, decimal_places=2)
    monto_contado = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    diferencia = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    estado = models.CharField(max_length=10, choices=ESTADOS, default=ABIERTA)
    fecha_apertura = models.DateTimeField("fecha de apertura")
    fecha_cierre = models.DateTimeField("fecha de cierre", null=True, blank=True)

    class Meta:
        db_table = "caja"
        verbose_name = "caja"
        verbose_name_plural = "cajas"
        ordering = ["-fecha_apertura"]
        permissions = [
            ("abrir_caja", "Puede abrir caja"),
            ("cerrar_caja", "Puede cerrar caja"),
            ("registrar_gasto", "Puede anotar un gasto de caja"),
            ("ver_cierres", "Puede ver los cierres de todos los turnos"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["usuario"],
                condition=models.Q(estado="abierta"),
                name="una_caja_abierta_por_usuario",
            ),
            models.CheckConstraint(
                condition=models.Q(cash_in__gte=0),
                name="caja_cash_in_no_negativo",
            ),
        ]

    def __str__(self):
        return f"Caja {self.pk} · {self.usuario} · {self.get_estado_display()}"


class Gasto(models.Model):
    caja = models.ForeignKey(
        Caja,
        on_delete=models.PROTECT,
        related_name="gastos",
        db_column="id_caja",
    )
    compra = models.OneToOneField(
        "compras.Compra",
        on_delete=models.PROTECT,
        related_name="gasto",
        db_column="id_compra",
        null=True,
        blank=True,
    )
    descripcion = models.CharField("descripción", max_length=200)
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    fecha = models.DateTimeField()

    class Meta:
        db_table = "gasto"
        verbose_name = "gasto"
        verbose_name_plural = "gastos"
        ordering = ["-fecha"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(monto__gt=0),
                name="gasto_monto_positivo",
            ),
        ]

    def __str__(self):
        return self.descripcion
