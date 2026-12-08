from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand

from catalogo.models import Categoria, Producto
from usuarios.demo import asegurar_catalogo
from configuracion.models import Configuracion
from inventario.models import Lote
from personas.models import Persona
from usuarios.models import Usuario


class Command(BaseCommand):
    help = "Carga usuarios, catálogo, lotes y la configuración del local."

    def handle(self, *args, **options):
        santiago = self._usuario(
            username="santiago",
            password="santiago123",
            first_name="Santiago",
            last_name="Quispe",
            es_admin=True,
        )
        self._usuario(
            username="carlos",
            password="carlos123",
            first_name="Carlos",
            last_name="Mamani",
            es_admin=False,
        )

        lacteos, _ = Categoria.objects.get_or_create(
            nombre="Lácteos",
            defaults={"descripcion": "Leche, yogur y queso"},
        )
        abarrotes, _ = Categoria.objects.get_or_create(
            nombre="Abarrotes",
            defaults={"descripcion": "Arroz, fideos y harina"},
        )
        Categoria.objects.get_or_create(
            nombre="Snacks",
            defaults={"descripcion": "Galletas, papas y golosinas"},
        )
        Categoria.objects.get_or_create(
            nombre="Papelería",
            defaults={"descripcion": "Cuadernos, lápices y útiles"},
        )
        Categoria.objects.get_or_create(
            nombre="Limpieza",
            defaults={"descripcion": "Detergente, jabón y desinfectantes"},
        )

        yogur = self._producto(
            barcode="7501234500011",
            nombre="Yogur natural 1 L",
            categoria=lacteos,
            usuario=santiago,
            stock_min=Decimal("4"),
            precio_costo=Decimal("3.50"),
            precio_venta=Decimal("5.00"),
            unidad=Producto.UNIDAD,
        )
        arroz = self._producto(
            barcode="7501234500028",
            nombre="Arroz",
            categoria=abarrotes,
            usuario=santiago,
            stock_min=Decimal("5"),
            precio_costo=Decimal("4.00"),
            precio_venta=Decimal("7.00"),
            unidad=Producto.KILO,
        )

        self._lote(yogur, "L1", date(2026, 11, 8), Decimal("3.50"), Decimal("8"))
        self._lote(yogur, "L2", date(2026, 12, 20), Decimal("3.80"), Decimal("12"))
        self._lote(arroz, "S1", None, Decimal("4.00"), Decimal("25"))
        asegurar_catalogo(santiago)

        Persona.objects.get_or_create(
            empresa="Lácteos del Valle",
            tipo_persona=Persona.PROVEEDOR,
            defaults={"nombre": "Luis", "apellido": "Vera", "telefono": "70000002"},
        )

        parametros = {
            "nombre_local": "Minimarket Santiago",
            "direccion": "Av. Principal 100",
            "telefono": "2200000",
            "mensaje_ticket": "Gracias por su compra",
        }
        for clave, valor in parametros.items():
            Configuracion.objects.get_or_create(clave=clave, defaults={"valor": valor})

        self.stdout.write(self.style.SUCCESS("Datos listos."))
        self.stdout.write("Administrador: santiago / santiago123")
        self.stdout.write("Cajero: carlos / carlos123")

    def _usuario(self, *, username, password, **datos):
        usuario, creado = Usuario.objects.get_or_create(username=username, defaults=datos)
        if creado:
            usuario.set_password(password)
            usuario.save()
            return usuario
        for campo, valor in datos.items():
            setattr(usuario, campo, valor)
        usuario.estado = Usuario.ACTIVO
        usuario.save()
        return usuario

    def _producto(self, *, barcode, **datos):
        producto, _ = Producto.objects.get_or_create(barcode=barcode, defaults=datos)
        return producto

    def _lote(self, producto, codigo, vencimiento, costo, cant):
        Lote.objects.get_or_create(
            producto=producto,
            codigo_lote=codigo,
            defaults={
                "fecha_vencimiento": vencimiento,
                "costo_unitario": costo,
                "cant_inicial": cant,
                "cant_actual": cant,
            },
        )
