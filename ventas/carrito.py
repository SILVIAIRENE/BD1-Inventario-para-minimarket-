from decimal import Decimal

from nucleo import cantidad

SESSION_KEY = "carrito"


def leer(session):
    return list(session.get(SESSION_KEY, []))


def guardar(session, lineas):
    session[SESSION_KEY] = lineas
    session.modified = True


def agregar(session, barcode, cant):
    lineas = leer(session)
    for linea in lineas:
        if linea["barcode"] == barcode:
            linea["cantidad"] = str(cantidad(Decimal(linea["cantidad"]) + cant))
            guardar(session, lineas)
            return
    lineas.append({"barcode": barcode, "cantidad": str(cant)})
    guardar(session, lineas)


def quitar(session, barcode):
    guardar(session, [linea for linea in leer(session) if linea["barcode"] != barcode])


def restar(session, barcode):
    lineas = leer(session)
    for linea in lineas:
        if linea["barcode"] == barcode:
            nueva = cantidad(Decimal(linea["cantidad"]) - 1)
            if nueva <= 0:
                quitar(session, barcode)
            else:
                linea["cantidad"] = str(nueva)
                guardar(session, lineas)
            return


def vaciar(session):
    session.pop(SESSION_KEY, None)
    session.modified = True
