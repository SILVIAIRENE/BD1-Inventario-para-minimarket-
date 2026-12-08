from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from catalogo.models import Categoria, Producto
from inventario.models import Lote
from usuarios.models import Usuario


class StockTests(TestCase):
    def setUp(self):
        self.admin = Usuario.objects.create_user(
            username="santiago",
            password="Clave-admin-1",
            first_name="Santiago",
            last_name="Perez",
            es_admin=True,
        )
        self.cajero = Usuario.objects.create_user(
            username="carlos",
            password="Clave-cajero-1",
            first_name="Carlos",
            last_name="Lopez",
        )
        categoria = Categoria.objects.create(nombre="Abarrotes")
        producto = Producto.objects.create(
            categoria=categoria,
            usuario=self.admin,
            barcode="779",
            nombre="Arroz",
            stock_min=Decimal("2"),
            precio_costo=Decimal("4.00"),
            precio_venta=Decimal("7.00"),
            unidad=Producto.KILO,
        )
        self.lote = Lote.objects.create(
            producto=producto,
            codigo_lote="S1",
            fecha_vencimiento=date(2026, 12, 1),
            costo_unitario=Decimal("4.00"),
            cant_inicial=Decimal("25"),
            cant_actual=Decimal("25"),
        )

    def test_el_cajero_no_entra_al_stock(self):
        self.client.login(username="carlos", password="Clave-cajero-1")
        self.assertEqual(self.client.get(reverse("inventario:stock")).status_code, 403)
        inicio = self.client.get(reverse("usuarios:panel"))
        self.assertNotContains(inicio, "Stock")

    def test_el_administrador_ajusta_la_cantidad_del_lote(self):
        self.client.login(username="santiago", password="Clave-admin-1")
        inicio = self.client.get(reverse("usuarios:panel"))
        self.assertContains(inicio, "Stock")
        self.assertContains(self.client.get(reverse("inventario:stock")), "Arroz")
        respuesta = self.client.post(
            reverse("inventario:stock"),
            {"lote": self.lote.pk, "cant_actual": "20"},
        )
        self.assertEqual(respuesta.status_code, 302)
        self.lote.refresh_from_db()
        self.assertEqual(self.lote.cant_actual, Decimal("20.000"))
