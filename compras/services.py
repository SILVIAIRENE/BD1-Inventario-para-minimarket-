from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from caja.models import Caja, Gasto
from compras.models import Compra, DetalleCompra
from inventario.models import Lote
from nucleo import cantidad, dinero
from personas.models import Persona


def registrar_compra(*, proveedor, usuario, lineas, caja=None):
    if not lineas:
        raise ValidationError("La compra no tiene productos.")
    if proveedor.tipo_persona != Persona.PROVEEDOR:
        raise ValidationError("La compra tiene que ser de un proveedor.")
    if proveedor.estado != Persona.ACTIVO:
        raise ValidationError("Ese proveedor está inactivo.")

    with transaction.atomic():
        if caja is not None:
            caja = Caja.objects.select_for_update().get(pk=caja.pk)
            if caja.estado != Caja.ABIERTA:
                raise ValidationError("Esa caja ya está cerrada.")
        compra = Compra.objects.create(
            proveedor=proveedor,
            usuario=usuario,
            caja=caja,
            fecha=timezone.now(),
            total=Decimal("0"),
        )
        total = Decimal("0")
        for numero, linea in enumerate(lineas, start=1):
            producto = linea["producto"]
            cant = cantidad(linea["cantidad"])
            costo = dinero(linea["costo"])
            if cant <= 0:
                raise ValidationError("La cantidad tiene que ser mayor a cero.")
            subtotal = dinero(cant * costo)
            lote = Lote.objects.create(
                producto=producto,
                codigo_lote=f"COM-{compra.pk}-{numero}",
                fecha_vencimiento=linea.get("vencimiento"),
                costo_unitario=costo,
                cant_inicial=cant,
                cant_actual=cant,
            )
            DetalleCompra.objects.create(
                compra=compra,
                producto=producto,
                lote=lote,
                cantidad=cant,
                costo_unitario=costo,
                subtotal=subtotal,
            )
            producto.precio_costo = costo
            producto.save(update_fields=["precio_costo"])
            total += subtotal
        compra.total = dinero(total)
        compra.save(update_fields=["total"])
        if caja is not None:
            if compra.total <= 0:
                raise ValidationError("Una compra pagada con la caja tiene que ser mayor a cero.")
            nombre = proveedor.empresa or proveedor.nombre
            Gasto.objects.create(
                caja=caja,
                compra=compra,
                descripcion=f"Compra #{compra.pk} · {nombre}"[:200],
                monto=compra.total,
                fecha=compra.fecha,
            )
        return compra
