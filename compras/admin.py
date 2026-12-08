from django.contrib import admin

from compras.models import Compra, DetalleCompra


class SoloLecturaAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Compra)
class CompraAdmin(SoloLecturaAdmin):
    list_display = ("id", "proveedor", "usuario", "caja", "fecha", "total")


@admin.register(DetalleCompra)
class DetalleCompraAdmin(SoloLecturaAdmin):
    list_display = ("compra", "producto", "cantidad", "costo_unitario", "subtotal")
