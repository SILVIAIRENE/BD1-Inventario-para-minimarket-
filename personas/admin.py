from django.contrib import admin

from personas.models import Persona


@admin.register(Persona)
class PersonaAdmin(admin.ModelAdmin):
    list_display = ("empresa", "nombre", "telefono", "estado")
    search_fields = ("nombre", "empresa", "telefono")
    exclude = ("tipo_persona",)

    def get_queryset(self, request):
        return super().get_queryset(request).filter(tipo_persona=Persona.PROVEEDOR)

    def save_model(self, request, obj, form, change):
        obj.tipo_persona = Persona.PROVEEDOR
        super().save_model(request, obj, form, change)
