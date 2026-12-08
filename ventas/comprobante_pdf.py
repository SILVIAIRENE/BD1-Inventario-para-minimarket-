from django.utils import timezone


def construir_pdf(venta, datos, lineas, piezas):
    local = datos.get("nombre_local") or "Minimarket Santiago"
    fecha = timezone.localtime(venta.fecha).strftime("%d/%m/%Y, %H:%M")
    ancho = 42
    corte = "-" * ancho
    filas = [
        _centro(local.upper(), ancho),
        _centro(str(venta.caja.usuario), ancho),
        _centro(datos.get("direccion") or "", ancho),
        _centro(f"Tel: {datos['telefono']}" if datos.get("telefono") else "", ancho),
        corte,
        _lados("COMPROBANTE DE VENTA", f"#{venta.pk}", ancho),
        _lados("Fecha y hora", fecha, ancho),
        _lados("Atendido por", str(venta.caja.usuario), ancho),
        _lados("Forma de pago", "EFECTIVO", ancho),
        corte,
        _lados("CANT  DETALLE", "P.UNIT   TOTAL", ancho),
        corte,
    ]
    for linea in lineas:
        izquierda = f"{_cant(linea['cantidad']):<4} {linea['nombre'][:16]}"
        derecha = f"{_dinero(linea['precio']):>7} {_dinero(linea['total']):>7}"
        filas.append(_lados(izquierda, derecha, ancho))
    filas.append(corte)
    if venta.descuento:
        filas.append(_lados("Descuento", _dinero(venta.descuento), ancho))
    filas.extend(
        [
            _lados("Total articulos", _cant(piezas), ancho),
            _lados("TOTAL A PAGAR", f"Bs {_dinero(venta.total)}", ancho),
            _lados("Recibido", f"Bs {_dinero(venta.monto_recibido)}", ancho),
            _lados("Cambio", f"Bs {_dinero(venta.vuelto)}", ancho),
            corte,
            _centro(datos.get("mensaje_ticket") or "Gracias por su compra", ancho),
            _centro("Documento interno de mostrador", ancho),
        ]
    )
    return _documento([fila for fila in filas if fila])


def _centro(texto, ancho):
    return str(texto).strip().center(ancho)


def _lados(izquierda, derecha, ancho):
    izquierda = str(izquierda).strip()
    derecha = str(derecha).strip()
    espacio = ancho - len(izquierda) - len(derecha)
    if espacio < 1:
        return f"{izquierda[: ancho - len(derecha) - 1]} {derecha}"
    return f"{izquierda}{' ' * espacio}{derecha}"


def _dinero(valor):
    return f"{valor:.2f}".replace(".", ",")


def _cant(valor):
    texto = f"{valor:.3f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def _documento(filas):
    comandos = ["BT", "/F1 11 Tf"]
    for indice, fila in enumerate(filas):
        if indice:
            comandos.append("0 -16 Td")
        else:
            comandos.append("48 800 Td")
        comandos.append(f"({_escapar(fila)}) Tj")
    comandos.append("ET")
    flujo = "\n".join(comandos).encode("latin-1")
    objetos = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Count 1 /Kids [3 0 R] >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        b"<< /Length " + str(len(flujo)).encode("ascii") + b" >>\nstream\n" + flujo + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n",
    ]
    objetos[3] = b"4 0 obj\n" + objetos[3]
    cuerpo = b"%PDF-1.4\n"
    offsets = [0]
    for objeto in objetos:
        offsets.append(len(cuerpo))
        cuerpo += objeto
    inicio = len(cuerpo)
    cuerpo += f"xref\n0 {len(offsets)}\n".encode("ascii")
    cuerpo += b"0000000000 65535 f \n"
    for offset in offsets[1:]:
        cuerpo += f"{offset:010d} 00000 n \n".encode("ascii")
    cuerpo += (
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{inicio}\n%%EOF\n".encode("ascii")
    )
    return cuerpo


def _escapar(texto):
    limpio = str(texto).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return limpio.encode("latin-1", "replace").decode("latin-1")
