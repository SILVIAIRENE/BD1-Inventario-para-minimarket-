from django.contrib.auth.models import Group, Permission
from django.db.utils import DatabaseError

ADMINISTRADOR = "Administrador"
CAJERO = "Cajero"

PERMISOS_CAJERO = (
    "registrar_venta",
)


def sincronizar_permisos_de_roles():
    admin, _ = Group.objects.get_or_create(name=ADMINISTRADOR)
    cajero, _ = Group.objects.get_or_create(name=CAJERO)
    admin.permissions.set(Permission.objects.all())
    cajero.permissions.set(Permission.objects.filter(codename__in=PERMISOS_CAJERO))
    return admin, cajero


def asignar_rol(usuario):
    if not usuario.pk:
        return
    admin, cajero = sincronizar_permisos_de_roles()
    if usuario.es_admin:
        usuario.groups.set([admin])
        return
    usuario.groups.set([cajero])


def crear_roles(sender, **kwargs):
    try:
        admin, cajero = sincronizar_permisos_de_roles()
        from usuarios.models import Usuario

        for usuario in Usuario.objects.all():
            grupo = admin if usuario.es_admin else cajero
            usuario.groups.set([grupo])
    except DatabaseError:
        return
