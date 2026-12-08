from django.conf import settings
from django.db import models


class Categoria(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.TextField("descripción", blank=True)

    class Meta:
        db_table = "categoria"
        verbose_name = "categoría"
        verbose_name_plural = "categorías"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    ACTIVO = "activo"
    INACTIVO = "inactivo"
    ESTADOS = [
        (ACTIVO, "Activo"),
        (INACTIVO, "Inactivo"),
    ]
    UNIDAD = "unidad"
    KILO = "kilo"
    LITRO = "litro"
    UNIDADES = [
        (UNIDAD, "Unidad"),
        (KILO, "Kilo"),
        (LITRO, "Litro"),
    ]

    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.PROTECT,
        related_name="productos",
        db_column="id_categoria",
    )
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="productos_registrados",
        db_column="id_usuario",
    )
    barcode = models.CharField("código de barras", max_length=32, unique=True)
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField("descripción", blank=True)
    stock_min = models.DecimalField("stock mínimo", max_digits=12, decimal_places=3)
    precio_costo = models.DecimalField("precio de costo", max_digits=12, decimal_places=2)
    precio_venta = models.DecimalField("precio de venta", max_digits=12, decimal_places=2)
    unidad = models.CharField(max_length=10, choices=UNIDADES, default=UNIDAD)
    estado = models.CharField(max_length=10, choices=ESTADOS, default=ACTIVO)

    class Meta:
        db_table = "producto"
        verbose_name = "producto"
        verbose_name_plural = "productos"
        ordering = ["nombre"]

    def __str__(self):
        return self.nombre
