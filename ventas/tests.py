from datetime import date
from decimal import Decimal

from django.test import RequestFactory, TestCase
from django.urls import reverse

from nucleo import paginar

from caja.services import abrir_caja, cerrar_caja, efectivo_esperado, registrar_gasto
from catalogo.models import Categoria, Producto
from inventario.models import Lote
from usuarios.models import Usuario
from ventas.models import Venta
from ventas.services import anular_venta, registrar_venta


class ReglasDeVentaYCajaTests(TestCase):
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
        self.lote_a = Lote.objects.create(
            producto=self.producto,
            codigo_lote="A",
            fecha_vencimiento=date(2026, 11, 5),
            costo_unitario=Decimal("6.00"),
            cant_inicial=Decimal("4"),
            cant_actual=Decimal("4"),
        )
        self.lote_b = Lote.objects.create(
            producto=self.producto,
            codigo_lote="B",
            fecha_vencimiento=date(2026, 12, 1),
            costo_unitario=Decimal("7.00"),
            cant_inicial=Decimal("10"),
            cant_actual=Decimal("10"),
        )

    def test_los_roles_separan_permisos(self):
        self.assertEqual(self.admin.rol, "Administrador")
        self.assertTrue(self.admin.is_staff)
        self.assertFalse(self.admin.is_superuser)
        self.assertTrue(self.admin.has_perm("ventas.ver_margen"))
        self.assertEqual(self.cajero.rol, "Cajero")
        self.assertFalse(self.cajero.is_staff)
        self.assertTrue(self.cajero.has_perm("ventas.registrar_venta"))
        self.assertFalse(self.cajero.has_perm("caja.abrir_caja"))
        self.assertFalse(self.cajero.has_perm("caja.registrar_gasto"))
        self.assertFalse(self.cajero.has_perm("ventas.ver_margen"))
        self.assertFalse(self.cajero.has_perm("configuracion.view_configuracion"))

    def test_la_venta_descuenta_el_lote_que_vence_primero_y_congela_el_precio(self):
        caja = abrir_caja(usuario=self.cajero, cash_in=Decimal("100"))
        venta = registrar_venta(
            caja=caja,
            lineas=[{"barcode": "779", "cantidad": "5"}],
            monto_recibido=Decimal("60"),
        )
        self.lote_a.refresh_from_db()
        self.lote_b.refresh_from_db()
        self.assertEqual(self.lote_a.cant_actual, Decimal("0"))
        self.assertEqual(self.lote_b.cant_actual, Decimal("9"))
        self.assertEqual(venta.total, Decimal("50.00"))
        self.assertEqual(venta.vuelto, Decimal("10.00"))
        costos = set(venta.detalles.values_list("costo_historico", flat=True))
        self.assertEqual(costos, {Decimal("6.00"), Decimal("7.00")})

        self.producto.precio_venta = Decimal("15.00")
        self.producto.save()
        self.assertEqual(venta.detalles.first().precio_historico, Decimal("10.00"))

    def test_el_cierre_resta_gastos_y_omite_la_venta_anulada(self):
        caja = abrir_caja(usuario=self.cajero, cash_in=Decimal("100"))
        venta = registrar_venta(
            caja=caja,
            lineas=[{"barcode": "779", "cantidad": "1"}],
            monto_recibido=Decimal("10"),
        )
        registrar_gasto(caja=caja, descripcion="Bolsas", monto=Decimal("3"))
        self.assertEqual(efectivo_esperado(caja), Decimal("107.00"))

        anular_venta(venta=venta)
        self.lote_a.refresh_from_db()
        self.assertEqual(self.lote_a.cant_actual, Decimal("4"))
        self.assertEqual(efectivo_esperado(caja), Decimal("97.00"))

        cerrada = cerrar_caja(caja=caja, monto_contado=Decimal("97"))
        self.assertEqual(cerrada.estado, "cerrada")
        self.assertEqual(cerrada.diferencia, Decimal("0.00"))
        venta.refresh_from_db()
        self.assertEqual(venta.estado, Venta.ANULADA)

    def test_el_cajero_no_entra_a_costos_ni_configuracion(self):
        self.client.login(username="carlos", password="Clave-cajero-1")
        self.assertEqual(self.client.get(reverse("ventas:margen")).status_code, 403)
        self.assertEqual(self.client.get(reverse("configuracion:lista")).status_code, 403)
        self.assertEqual(self.client.get(reverse("caja:cierres")).status_code, 403)
        self.assertEqual(self.client.get(reverse("ventas:vender")).status_code, 200)
        self.assertEqual(self.client.get(reverse("caja:actual")).status_code, 403)
        self.assertNotContains(self.client.get(reverse("ventas:vender")), reverse("caja:actual"))

    def test_el_administrador_ve_el_margen(self):
        self.client.login(username="santiago", password="Clave-admin-1")
        self.assertEqual(self.client.get(reverse("ventas:margen")).status_code, 200)

    def test_el_cajero_cobra_desde_la_pantalla(self):
        self.client.login(username="carlos", password="Clave-cajero-1")
        abrir_caja(usuario=self.cajero, cash_in=Decimal("50.00"))
        self.client.post(reverse("ventas:agregar"), {"barcode": "779", "cantidad": "2"})
        respuesta = self.client.post(
            reverse("ventas:confirmar"),
            {"monto_recibido": "30.00", "descuento": "0"},
        )
        self.assertEqual(respuesta.status_code, 302)
        self.lote_a.refresh_from_db()
        self.assertEqual(self.lote_a.cant_actual, Decimal("2.000"))
        ticket = self.client.get(respuesta["Location"])
        self.assertContains(ticket, "Venta registrada")
        self.assertContains(ticket, "Cambio")
        self.assertNotContains(ticket, "6.00")

    def test_el_cobro_con_coma_abre_el_ticket(self):
        self.client.login(username="carlos", password="Clave-cajero-1")
        abrir_caja(usuario=self.cajero, cash_in=Decimal("50.00"))
        self.client.post(reverse("ventas:agregar"), {"barcode": "779", "cantidad": "1"})
        respuesta = self.client.post(
            reverse("ventas:confirmar"),
            {"monto_recibido": "10,00", "descuento": "0"},
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn("comprobante=", respuesta["Location"])
        ticket = self.client.get(respuesta["Location"])
        self.assertContains(ticket, "Venta registrada")
        self.assertContains(ticket, "Yogur")
        venta = Venta.objects.latest("pk")
        pagina = self.client.get(reverse("ventas:ticket", args=[venta.pk]))
        self.assertContains(pagina, "Comprobante de venta")
        self.assertContains(pagina, "EFECTIVO")
        pdf = self.client.get(reverse("ventas:pdf", args=[venta.pk]))
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        self.assertTrue(pdf.content.startswith(b"%PDF"))

    def test_los_paneles_muestran_la_paginacion(self):
        self.client.login(username="santiago", password="Clave-admin-1")
        for nombre in ("usuarios:panel", "ventas:margen", "caja:cierres", "configuracion:lista"):
            respuesta = self.client.get(reverse(nombre))
            self.assertContains(respuesta, "Página 1 de")
            self.assertContains(respuesta, "Anterior")
            self.assertContains(respuesta, "Siguiente")
        self.client.post(reverse("caja:abrir"), {"cash_in": "20"})
        caja = self.client.get(reverse("caja:actual"))
        self.assertContains(caja, "Página 1 de")
        self.assertNotContains(caja, "Sale dinero")
        admin = self.client.get("/admin/catalogo/producto/")
        self.assertContains(admin, "Página 1 de")

    def test_la_segunda_pagina_conserva_el_enlace_de_vuelta(self):
        from configuracion.models import Configuracion

        for numero in range(9):
            Configuracion.objects.create(clave=f"clave-{numero}", valor="dato")
        self.client.login(username="santiago", password="Clave-admin-1")
        respuesta = self.client.get(reverse("configuracion:lista") + "?page=2")
        self.assertContains(respuesta, "Página 2 de 2")
        self.assertContains(respuesta, "page=1")
        self.assertContains(respuesta, "clave-8")
        self.assertNotContains(respuesta, "clave-0")


class PaginarTests(TestCase):
    def test_arma_la_pagina_y_los_enlaces(self):
        request = RequestFactory().get("/?page=2&vence=1")
        pagina = paginar(request, list(range(10)), tamano=8)
        self.assertEqual(list(pagina), [8, 9])
        self.assertEqual(pagina.number, 2)
        self.assertIn("page=1", pagina.url_anterior)
        self.assertIn("vence=1", pagina.url_anterior)
