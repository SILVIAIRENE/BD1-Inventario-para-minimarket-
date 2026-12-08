from django.contrib import admin

from ventas.models import DetalleVenta, Venta


class SoloLecturaAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class DetalleInline(admin.TabularInline):
    model = DetalleVenta
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Venta)
class VentaAdmin(SoloLecturaAdmin):
    list_display = ("id", "caja", "persona", "total", "monto_recibido", "descuento", "estado", "fecha")
    list_filter = ("estado",)
    inlines = [DetalleInline]


@admin.register(DetalleVenta)
class DetalleVentaAdmin(SoloLecturaAdmin):
    list_display = ("venta", "lote", "cantidad", "precio_historico", "costo_historico", "subtotal")
