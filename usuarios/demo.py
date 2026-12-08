from datetime import datetime, time, timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from caja.models import Caja, Gasto
from caja.services import abrir_caja, efectivo_esperado
from catalogo.models import Categoria, Producto
from compras.services import registrar_compra
from configuracion.models import Configuracion
from inventario.models import Lote
from nucleo import cantidad, dinero
from personas.models import Persona
from ventas.models import DetalleVenta, Venta

MARCA = "demo_semana"


def asegurar_catalogo(usuario):
    categorias = {}
    for nombre, descripcion in (
        ("Lácteos", "Leche, yogur y queso"),
        ("Abarrotes", "Arroz, fideos, aceite y azúcar"),
        ("Snacks", "Galletas, papas y golosinas"),
        ("Papelería", "Cuadernos, lápices y útiles"),
        ("Limpieza", "Detergente, jabón y desinfectantes"),
    ):
        categorias[nombre], _ = Categoria.objects.get_or_create(
            nombre=nombre,
            defaults={"descripcion": descripcion},
        )

    for fila in _productos():
        categoria = categorias[fila["categoria"]]
        producto, _ = Producto.objects.get_or_create(
            barcode=fila["barcode"],
            defaults={
                "nombre": fila["nombre"],
                "categoria": categoria,
                "usuario": usuario,
                "stock_min": Decimal(fila["minimo"]),
                "precio_costo": Decimal(fila["costo"]),
                "precio_venta": Decimal(fila["venta"]),
                "unidad": fila["unidad"],
                "descripcion": fila["descripcion"],
            },
        )
        Lote.objects.get_or_create(
            producto=producto,
            codigo_lote="DEMO",
            defaults={
                "fecha_vencimiento": fila["vence"],
                "costo_unitario": Decimal(fila["costo"]),
                "cant_inicial": Decimal(fila["stock"]),
                "cant_actual": Decimal(fila["stock"]),
            },
        )

    for fila in _proveedores():
        Persona.objects.get_or_create(
            empresa=fila["empresa"],
            tipo_persona=Persona.PROVEEDOR,
            defaults={
                "nombre": fila["contacto"],
                "telefono": fila["telefono"],
                "direccion": fila["direccion"],
                "descripcion": fila["descripcion"],
                "estado": Persona.ACTIVO,
            },
        )
    return categorias


def cargar_semana(admin, cajero):
    if Configuracion.objects.filter(clave=MARCA).exists():
        return False
    asegurar_catalogo(admin)
    with transaction.atomic():
        hoy = timezone.localdate()
        for atras in range(6, 0, -1):
            _dia(admin, cajero, hoy - timedelta(days=atras), atras)
        _ventas_de_hoy(cajero)
        Configuracion.objects.create(clave=MARCA, valor=hoy.isoformat())
    return True


def _dia(admin, cajero, dia, atras):
    apertura = _hora(dia, 8, 5)
    cierre = _hora(dia, 21, 10)
    caja = Caja.objects.create(
        usuario=cajero,
        cash_in=Decimal("120.00"),
        estado=Caja.CERRADA,
        fecha_apertura=apertura,
        fecha_cierre=cierre,
    )
    for indice, (hora, minuto, lineas) in enumerate(_canastas(atras)):
        _vender(caja, _hora(dia, hora, minuto), lineas)
    if atras % 2 == 0:
        _compra_del_dia(admin, caja, dia, atras, pagada=atras in (6, 2))
    Gasto.objects.create(
        caja=caja,
        descripcion=_gastos()[atras % len(_gastos())][0],
        monto=Decimal(_gastos()[atras % len(_gastos())][1]),
        fecha=_hora(dia, 15, 20),
    )
    esperado = efectivo_esperado(caja)
    faltante = Decimal("3.00") if atras % 2 else Decimal("0.00")
    caja.monto_contado = dinero(esperado - faltante)
    caja.diferencia = dinero(caja.monto_contado - esperado)
    caja.save(update_fields=["monto_contado", "diferencia"])


def _ventas_de_hoy(cajero):
    caja = Caja.objects.filter(usuario=cajero, estado=Caja.ABIERTA).first()
    if caja is None:
        caja = Caja.objects.filter(estado=Caja.ABIERTA).first()
    if caja is None:
        caja = abrir_caja(usuario=cajero, cash_in=Decimal("120.00"))
    ahora = timezone.localtime()
    for indice, (_hora_venta, _minuto, lineas) in enumerate(_canastas(0)[:3]):
        _vender(caja, ahora.replace(hour=9 + indice * 2, minute=15, second=0, microsecond=0), lineas)


def _vender(caja, cuando, lineas):
    detalles = []
    for codigo, pedida in lineas:
        producto = Producto.objects.filter(barcode=codigo, estado=Producto.ACTIVO).first()
        if producto is None:
            return
        restante = cantidad(pedida)
        for lote in producto.lotes.select_for_update().con_stock().fefo():
            if restante <= 0:
                break
            usa = cantidad(min(lote.cant_actual, restante))
            if usa <= 0:
                continue
            precio = dinero(producto.precio_venta)
            detalles.append((lote, usa, precio, dinero(lote.costo_unitario), dinero(usa * precio)))
            restante = cantidad(restante - usa)
        if restante > 0:
            return
    total = dinero(sum((item[4] for item in detalles), Decimal("0")))
    recibido = _billete(lineas, total)
    venta = Venta.objects.create(
        caja=caja,
        total=total,
        monto_recibido=recibido,
        descuento=Decimal("0"),
        fecha=cuando,
        estado=Venta.REGISTRADA,
    )
    for lote, usa, precio, costo, subtotal in detalles:
        lote.cant_actual = cantidad(lote.cant_actual - usa)
        lote.save(update_fields=["cant_actual"])
        DetalleVenta.objects.create(
            venta=venta,
            lote=lote,
            cantidad=usa,
            precio_historico=precio,
            costo_historico=costo,
            subtotal=subtotal,
        )


def _compra_del_dia(admin, caja, dia, atras, pagada):
    planes = {
        6: ("Lácteos del Valle", [("7501234501018", "12", "6.50", 25), ("7501234501032", "10", "4.00", 40)]),
        4: ("Molino San Gabriel", [("7501234501049", "20", "3.20", None), ("7501234501070", "15", "4.00", None)]),
        2: ("Snacks del Alto", [("7501234501087", "24", "2.00", 90), ("7501234501100", "12", "6.00", 120)]),
    }
    if atras not in planes:
        return
    empresa, lineas = planes[atras]
    proveedor = Persona.objects.get(empresa=empresa, tipo_persona=Persona.PROVEEDOR)
    compra = registrar_compra(
        proveedor=proveedor,
        usuario=admin,
        lineas=[
            {
                "producto": Producto.objects.get(barcode=codigo),
                "cantidad": cant,
                "costo": costo,
                "vencimiento": timezone.localdate() + timedelta(days=dias) if dias else None,
            }
            for codigo, cant, costo, dias in lineas
        ],
    )
    compra.fecha = _hora(dia, 9, 40)
    if pagada:
        compra.caja = caja
        Gasto.objects.create(
            caja=caja,
            compra=compra,
            descripcion=f"Compra #{compra.pk} · {empresa}"[:200],
            monto=compra.total,
            fecha=compra.fecha,
        )
    compra.save(update_fields=["fecha", "caja"])


def _billete(lineas, total=None):
    if total is None:
        total = Decimal("0")
        for codigo, cant in lineas:
            producto = Producto.objects.filter(barcode=codigo).first()
            if producto:
                total += dinero(Decimal(cant) * producto.precio_venta)
    for billete in (10, 20, 50, 100, 200):
        if Decimal(billete) >= total:
            return Decimal(billete)
    return dinero(total)


def _hora(dia, hora, minuto):
    return timezone.make_aware(datetime.combine(dia, time(hora, minuto)))


def _canastas(atras):
    grupos = (
        (
            (9, 10, (("7501234501018", "1"), ("7501234501087", "2"))),
            (11, 25, (("7501234500011", "2"), ("7501234501117", "1"))),
            (13, 5, (("7501234501049", "1"), ("7501234501056", "1"))),
            (16, 40, (("7501234501131", "1"), ("7501234501155", "2"))),
            (18, 15, (("7501234501179", "1"), ("7501234501186", "2"))),
        ),
        (
            (9, 20, (("7501234500028", "1"), ("7501234501070", "1"))),
            (12, 5, (("7501234501100", "1"), ("7501234501094", "2"))),
            (14, 30, (("7501234501032", "1"), ("7501234501025", "0.5"))),
            (17, 10, (("7501234501148", "3"), ("7501234501162", "2"))),
            (19, 5, (("7501234501193", "1"), ("7501234501209", "2"))),
        ),
    )
    return grupos[atras % 2]


def _gastos():
    return (
        ("Bolsas", "5.00"),
        ("Flete", "12.00"),
        ("Recarga de teléfono", "10.00"),
        ("Hielo", "8.00"),
    )


def _proveedores():
    return (
        {
            "empresa": "Lácteos del Valle",
            "contacto": "Luis",
            "telefono": "70000002",
            "direccion": "Av. Blanco Galindo km 8",
            "descripcion": "Leche, yogur, queso y mantequilla",
        },
        {
            "empresa": "Molino San Gabriel",
            "contacto": "Rosa",
            "telefono": "70011220",
            "direccion": "Parque Industrial, Manzana 4",
            "descripcion": "Arroz, fideo, harina y azúcar",
        },
        {
            "empresa": "Snacks del Alto",
            "contacto": "Mario",
            "telefono": "70133445",
            "direccion": "Av. 6 de Agosto 220",
            "descripcion": "Galletas, papas, refrescos y golosinas",
        },
        {
            "empresa": "Útiles El Estudiante",
            "contacto": "Ana",
            "telefono": "72290817",
            "direccion": "Calle Jordán 45",
            "descripcion": "Cuadernos, lápices y bolígrafos",
        },
        {
            "empresa": "Limpieza Santa Cruz",
            "contacto": "Pedro",
            "telefono": "76022190",
            "direccion": "Av. Santos Dumont 890",
            "descripcion": "Detergente, jabón y lavandina",
        },
    )


def _productos():
    hoy = timezone.localdate()

    def vence(dias):
        return hoy + timedelta(days=dias) if dias else None

    filas = (
        ("7501234500011", "Yogur natural 1 L", "Lácteos", Producto.UNIDAD, "4", "3.50", "5.00", "Yogur de litro", 20, "24"),
        ("7501234500028", "Arroz", "Abarrotes", Producto.KILO, "5", "4.00", "7.00", "Arroz a granel", None, "30"),
        ("7501234501018", "Leche entera 1 L", "Lácteos", Producto.UNIDAD, "6", "6.50", "8.00", "Leche fresca", 25, "24"),
        ("7501234501025", "Queso criollo", "Lácteos", Producto.KILO, "2", "28.00", "36.00", "Queso por kilo", 12, "8"),
        ("7501234501032", "Mantequilla 100 g", "Lácteos", Producto.UNIDAD, "4", "4.00", "6.50", "Mantequilla en barra", 40, "18"),
        ("7501234501049", "Fideo espagueti", "Abarrotes", Producto.UNIDAD, "8", "3.20", "5.00", "Paquete de 400 g", None, "30"),
        ("7501234501056", "Aceite 900 ml", "Abarrotes", Producto.LITRO, "4", "9.00", "12.50", "Aceite vegetal", None, "16"),
        ("7501234501063", "Azúcar", "Abarrotes", Producto.KILO, "6", "5.00", "7.50", "Azúcar blanca", None, "20"),
        ("7501234501070", "Harina 1 kg", "Abarrotes", Producto.KILO, "4", "4.00", "6.00", "Harina de trigo", None, "18"),
        ("7501234501087", "Galleta María", "Snacks", Producto.UNIDAD, "10", "2.00", "3.50", "Paquete de galletas", 90, "40"),
        ("7501234501094", "Papas fritas", "Snacks", Producto.UNIDAD, "8", "2.50", "4.00", "Bolsa de 40 g", 60, "30"),
        ("7501234501100", "Refresco cola 2 L", "Snacks", Producto.LITRO, "6", "6.00", "9.00", "Bebida de dos litros", 120, "20"),
        ("7501234501117", "Chocolate", "Snacks", Producto.UNIDAD, "8", "1.50", "3.00", "Barra de 20 g", 150, "36"),
        ("7501234501124", "Chicle", "Snacks", Producto.UNIDAD, "10", "0.50", "1.00", "Chicle de menta", None, "50"),
        ("7501234501131", "Cuaderno 100 hojas", "Papelería", Producto.UNIDAD, "5", "6.00", "9.50", "Cuaderno universitario", None, "20"),
        ("7501234501148", "Lápiz negro", "Papelería", Producto.UNIDAD, "12", "0.80", "1.50", "Lápiz HB", None, "40"),
        ("7501234501155", "Bolígrafo azul", "Papelería", Producto.UNIDAD, "10", "1.20", "2.50", "Bolígrafo de tinta", None, "30"),
        ("7501234501162", "Borrador", "Papelería", Producto.UNIDAD, "8", "0.70", "1.50", "Borrador blanco", None, "24"),
        ("7501234501179", "Detergente 1 kg", "Limpieza", Producto.KILO, "3", "8.00", "12.00", "Detergente en polvo", None, "12"),
        ("7501234501186", "Jabón de tocador", "Limpieza", Producto.UNIDAD, "6", "2.00", "3.50", "Jabón individual", None, "20"),
        ("7501234501193", "Lavandina 1 L", "Limpieza", Producto.LITRO, "4", "4.00", "6.50", "Lavandina", None, "14"),
        ("7501234501209", "Esponja", "Limpieza", Producto.UNIDAD, "6", "1.50", "3.00", "Esponja de cocina", None, "16"),
    )
    return (
        {
            "barcode": barcode,
            "nombre": nombre,
            "categoria": categoria,
            "unidad": unidad,
            "minimo": minimo,
            "costo": costo,
            "venta": venta,
            "descripcion": descripcion,
            "vence": vence(dias),
            "stock": stock,
        }
        for barcode, nombre, categoria, unidad, minimo, costo, venta, descripcion, dias, stock in filas
    )
