from django.db import models


class Configuracion(models.Model):
    clave = models.CharField(max_length=80, unique=True)
    valor = models.TextField()

    class Meta:
        db_table = "configuracion"
        verbose_name = "configuración"
        verbose_name_plural = "configuración"
        ordering = ["clave"]

    def __str__(self):
        return self.clave
