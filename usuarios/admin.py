from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from usuarios.models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ("username", "first_name", "last_name", "es_admin", "estado", "is_active")
    list_filter = ("es_admin", "estado", "is_active")
    search_fields = ("username", "first_name", "last_name", "email")
    fieldsets = UserAdmin.fieldsets + (
        ("Rol del minimarket", {"fields": ("estado", "es_admin")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "Datos y rol",
            {"fields": ("first_name", "last_name", "email", "estado", "es_admin")},
        ),
    )
