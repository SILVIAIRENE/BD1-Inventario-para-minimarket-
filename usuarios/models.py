from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    ACTIVO = "activo"
    INACTIVO = "inactivo"
    ESTADOS = [
        (ACTIVO, "Activo"),
        (INACTIVO, "Inactivo"),
    ]

    first_name = models.CharField("nombre", max_length=80, db_column="nombre")
    last_name = models.CharField("apellido", max_length=80, db_column="apellido")
    estado = models.CharField(max_length=10, choices=ESTADOS, default=ACTIVO)
    es_admin = models.BooleanField(
        "es administrador",
        default=False,
        help_text="El administrador ve costos, reportes y configuración. El cajero cobra y abre caja.",
    )

    class Meta:
        db_table = "usuario"
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    REQUIRED_FIELDS = ["first_name", "last_name"]

    def __str__(self):
        nombre = self.get_full_name().strip()
        return nombre or self.username

    @property
    def rol(self):
        if self.es_admin:
            return "Administrador"
        return "Cajero"

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.es_admin = True
        self.is_active = self.estado == self.ACTIVO
        self.is_staff = self.es_admin
        super().save(*args, **kwargs)
        from usuarios.roles import asignar_rol

        asignar_rol(self)
