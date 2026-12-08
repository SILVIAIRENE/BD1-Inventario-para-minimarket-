from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from caja.models import Caja, Gasto
from caja.services import abrir_caja, cerrar_caja, efectivo_esperado
from catalogo.models import Categoria, Producto
from compras.services import registrar_compra
from inventario.models import Lote
from personas.models import Persona
from usuarios.models import Usuario


class ComprasTests(TestCase):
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
        categoria = Categoria.objects.create(nombre="Lácteos")
        self.producto = Producto.objects.create(
            categoria=categoria,
            usuario=self.admin,
            barcode="779",
            nombre="Yogur",
            stock_min=Decimal("2"),
            precio_costo=Decimal("6.00"),
            precio_venta=Decimal("10.00"),
            unidad=Producto.UNIDAD,
        )
        self.proveedor = Persona.objects.create(
            nombre="Luis",
            empresa="Lácteos del Valle",
            telefono="70000002",
            tipo_persona=Persona.PROVEEDOR,
        )

    def test_la_compra_crea_lote_y_actualiza_el_costo(self):
        compra = registrar_compra(
            proveedor=self.proveedor,
            usuario=self.admin,
            lineas=[{"producto": self.producto, "cantidad": "3", "costo": "4.50"}],
        )
        self.producto.refresh_from_db()
        lote = Lote.objects.get(producto=self.producto)
        self.assertEqual(compra.total, Decimal("13.50"))
        self.assertEqual(lote.cant_actual, Decimal("3.000"))
        self.assertEqual(lote.costo_unitario, Decimal("4.50"))
        self.assertEqual(self.producto.precio_costo, Decimal("4.50"))

    def test_la_compra_pagada_con_la_caja_baja_el_efectivo(self):
        caja = abrir_caja(usuario=self.cajero, cash_in=Decimal("100"))
        compra = registrar_compra(
            proveedor=self.proveedor,
            usuario=self.admin,
            lineas=[{"producto": self.producto, "cantidad": "3", "costo": "4.50"}],
            caja=caja,
        )
        gasto = Gasto.objects.get()
        self.assertEqual(compra.caja_id, caja.pk)
        self.assertEqual(gasto.compra_id, compra.pk)
        self.assertEqual(gasto.monto, Decimal("13.50"))
        self.assertEqual(efectivo_esperado(caja), Decimal("86.50"))

    def test_sin_marcar_la_caja_el_efectivo_no_cambia(self):
        caja = abrir_caja(usuario=self.cajero, cash_in=Decimal("100"))
        registrar_compra(
            proveedor=self.proveedor,
            usuario=self.admin,
            lineas=[{"producto": self.producto, "cantidad": "1", "costo": "4"}],
        )
        self.assertEqual(caja.gastos.count(), 0)
        self.assertEqual(efectivo_esperado(caja), Decimal("100.00"))

    def test_una_caja_cerrada_no_paga_la_compra(self):
        caja = abrir_caja(usuario=self.cajero, cash_in=Decimal("100"))
        cerrar_caja(caja=caja, monto_contado=Decimal("100"))
        with self.assertRaises(ValidationError):
            registrar_compra(
                proveedor=self.proveedor,
                usuario=self.admin,
                lineas=[{"producto": self.producto, "cantidad": "1", "costo": "4"}],
                caja=caja,
            )
        self.assertEqual(Caja.objects.get().estado, Caja.CERRADA)

    def test_el_formulario_descuenta_la_unica_caja_abierta(self):
        abrir_caja(usuario=self.cajero, cash_in=Decimal("80"))
        self.client.force_login(self.admin)
        respuesta = self.client.post(
            reverse("compras:nueva"),
            {
                "proveedor": self.proveedor.pk,
                "pagada_con_caja": "on",
                "form-TOTAL_FORMS": "1",
                "form-INITIAL_FORMS": "0",
                "form-MIN_NUM_FORMS": "0",
                "form-MAX_NUM_FORMS": "1000",
                "form-0-producto": self.producto.pk,
                "form-0-cantidad": "2",
                "form-0-costo": "4.00",
                "form-0-vencimiento": "",
            },
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(efectivo_esperado(Caja.objects.get()), Decimal("72.00"))
        self.assertContains(self.client.get(respuesta["Location"]), "Carlos")

    def test_un_proveedor_inactivo_no_recibe_compras(self):
        self.proveedor.estado = Persona.INACTIVO
        self.proveedor.save()
        with self.assertRaises(ValidationError):
            registrar_compra(
                proveedor=self.proveedor,
                usuario=self.admin,
                lineas=[{"producto": self.producto, "cantidad": "1", "costo": "4"}],
            )

    def test_el_administrador_ve_proveedores_y_el_cajero_no(self):
        self.client.force_login(self.admin)
        alta = self.client.post(
            reverse("personas:proveedor_nuevo"),
            {
                "empresa": "Avícola Sofía",
                "nombre": "",
                "telefono": "33520011",
                "direccion": "Av. Cristo Redentor",
                "descripcion": "Huevos frescos",
                "estado": "activo",
            },
        )
        self.assertEqual(alta.status_code, 302)
        lista = self.client.get(reverse("personas:proveedores"))
        self.assertContains(lista, "Avícola Sofía")
        self.assertContains(lista, "Compras")
        self.client.force_login(self.cajero)
        self.assertEqual(self.client.get(reverse("compras:lista")).status_code, 403)
        self.assertEqual(self.client.get(reverse("personas:proveedores")).status_code, 403)
