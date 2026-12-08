from django.contrib import admin

from catalogo.models import Categoria, Producto


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    search_fields = ("nombre",)
    list_display = ("nombre", "descripcion")


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = (
        "nombre",
        "barcode",
        "categoria",
        "precio_venta",
        "precio_costo",
        "stock_min",
        "unidad",
        "estado",
    )
    list_filter = ("estado", "categoria", "unidad")
    search_fields = ("nombre", "barcode")
    autocomplete_fields = ("categoria", "usuario")

    def save_model(self, request, obj, form, change):
        if not obj.usuario_id:
            obj.usuario = request.user
        super().save_model(request, obj, form, change)
