from django.db import models
from django.utils import timezone


class Persona(models.Model):
    CLIENTE = "cliente"
    PROVEEDOR = "proveedor"
    TIPOS = [
        (CLIENTE, "Cliente"),
        (PROVEEDOR, "Proveedor"),
    ]
    ACTIVO = "activo"
    INACTIVO = "inactivo"
    ESTADOS = [
        (ACTIVO, "Activo"),
        (INACTIVO, "Inactivo"),
    ]

    nombre = models.CharField(max_length=80)
    apellido = models.CharField(max_length=80, blank=True)
    empresa = models.CharField(max_length=120, blank=True)
    direccion = models.CharField("dirección", max_length=200, blank=True)
    telefono = models.CharField("teléfono", max_length=30, blank=True)
    descripcion = models.TextField("descripción", blank=True, default="")
    tipo_persona = models.CharField("tipo", max_length=20, choices=TIPOS)
    estado = models.CharField(max_length=10, choices=ESTADOS, default=ACTIVO)
    fecha_registro = models.DateTimeField("registro", default=timezone.now)

    class Meta:
        db_table = "persona"
        verbose_name = "persona"
        verbose_name_plural = "personas"
        ordering = ["tipo_persona", "apellido", "nombre"]

    def __str__(self):
        persona = f"{self.nombre} {self.apellido}".strip()
        if self.empresa:
            return f"{self.empresa} ({persona})" if persona else self.empresa
        return persona
