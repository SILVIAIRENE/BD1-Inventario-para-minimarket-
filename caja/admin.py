from django.contrib import admin

from caja.models import Caja, Gasto


class SoloLecturaAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Caja)
class CajaAdmin(SoloLecturaAdmin):
    list_display = (
        "id",
        "usuario",
        "estado",
        "cash_in",
        "monto_contado",
        "diferencia",
        "fecha_apertura",
        "fecha_cierre",
    )
    list_filter = ("estado",)


@admin.register(Gasto)
class GastoAdmin(SoloLecturaAdmin):
    list_display = ("caja", "descripcion", "monto", "fecha")
