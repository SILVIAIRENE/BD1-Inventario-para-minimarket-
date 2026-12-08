from django.core.management.base import BaseCommand

from usuarios.demo import asegurar_catalogo, cargar_semana
from usuarios.models import Usuario


class Command(BaseCommand):
    help = "Llena las categorías y carga una semana de ventas, compras y turnos."

    def handle(self, *args, **options):
        admin = Usuario.objects.get(username="santiago")
        cajero = Usuario.objects.get(username="carlos")
        asegurar_catalogo(admin)
        if cargar_semana(admin, cajero):
            self.stdout.write(self.style.SUCCESS("Semana de demo cargada."))
            return
        self.stdout.write("El catálogo ya está completo y la semana de demo ya estaba cargada.")
