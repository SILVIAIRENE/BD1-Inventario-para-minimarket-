from django.apps import AppConfig


class UsuariosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "usuarios"

    def ready(self):
        from django.contrib import admin
        from django.db.models.signals import post_migrate

        from usuarios.roles import crear_roles

        admin.site.site_header = "Minimarket Santiago"
        admin.site.site_title = "Minimarket Santiago"
        admin.site.index_title = "Administración"
        admin.ModelAdmin.list_per_page = 8
        post_migrate.connect(crear_roles, dispatch_uid="usuarios.crear_roles")
