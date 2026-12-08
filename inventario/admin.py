from django.contrib import admin

from inventario.models import Lote


@admin.register(Lote)
class LoteAdmin(admin.ModelAdmin):
    list_display = (
        "producto",
        "codigo_lote",
        "fecha_vencimiento",
        "costo_unitario",
        "cant_inicial",
        "cant_actual",
    )
    list_filter = ("fecha_vencimiento",)
    search_fields = ("codigo_lote", "producto__nombre", "producto__barcode")
    autocomplete_fields = ("producto",)
