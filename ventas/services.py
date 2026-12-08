from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from caja.models import Caja
from catalogo.models import Producto
from inventario.models import Lote
from nucleo import cantidad, dinero
from ventas.models import DetalleVenta, Venta


def registrar_venta(*, caja, lineas, monto_recibido, descuento=Decimal("0"), persona=None):
    if not lineas:
        raise ValidationError("La venta no tiene productos.")

    with transaction.atomic():
        caja = Caja.objects.select_for_update().get(pk=caja.pk)
        if caja.estado != Caja.ABIERTA:
            raise ValidationError("No hay una caja abierta para cobrar.")

        detalles = []
        for linea in lineas:
            barcode = str(linea["barcode"]).strip()
            por_vender = cantidad(linea["cantidad"])
            if por_vender <= 0:
                raise ValidationError("La cantidad tiene que ser mayor a cero.")
            producto = (
                Producto.objects.select_for_update()
                .filter(barcode=barcode, estado=Producto.ACTIVO)
                .first()
            )
            if producto is None:
                raise ValidationError(f"No existe un producto activo con el código {barcode}.")

            restante = por_vender
            lotes = producto.lotes.select_for_update().con_stock().fefo()
            for lote in lotes:
                if restante <= 0:
                    break
                usa = cantidad(min(lote.cant_actual, restante))
                if usa <= 0:
                    continue
                precio = dinero(producto.precio_venta)
                costo = dinero(lote.costo_unitario)
                detalles.append(
                    {
                        "lote": lote,
                        "cantidad": usa,
                        "precio": precio,
                        "costo": costo,
                        "subtotal": dinero(usa * precio),
                    }
                )
                restante = cantidad(restante - usa)
            if restante > 0:
                raise ValidationError(f"Sin stock suficiente de {producto.nombre}.")

        bruto = sum((item["subtotal"] for item in detalles), Decimal("0"))
        rebaja = dinero(descuento or 0)
        if rebaja < 0 or rebaja > bruto:
            raise ValidationError("El descuento no puede superar el total de los productos.")
        total = dinero(bruto - rebaja)
        recibido = dinero(monto_recibido)
        if recibido < total:
            raise ValidationError("El monto recibido no cubre el total.")

        venta = Venta.objects.create(
            caja=caja,
            persona=persona,
            total=total,
            monto_recibido=recibido,
            descuento=rebaja,
            fecha=timezone.now(),
            estado=Venta.REGISTRADA,
        )
        for item in detalles:
            lote = item["lote"]
            lote.cant_actual = cantidad(lote.cant_actual - item["cantidad"])
            lote.save(update_fields=["cant_actual"])
            DetalleVenta.objects.create(
                venta=venta,
                lote=lote,
                cantidad=item["cantidad"],
                precio_historico=item["precio"],
                costo_historico=item["costo"],
                subtotal=item["subtotal"],
            )
        return venta


def anular_venta(*, venta):
    with transaction.atomic():
        venta = Venta.objects.select_for_update().select_related("caja").get(pk=venta.pk)
        if venta.estado != Venta.REGISTRADA:
            raise ValidationError("La venta ya está anulada.")
        if venta.caja.estado != Caja.ABIERTA:
            raise ValidationError("Solo se anula una venta mientras el turno sigue abierto.")
        for detalle in venta.detalles.select_related("lote"):
            lote = Lote.objects.select_for_update().get(pk=detalle.lote_id)
            lote.cant_actual = cantidad(lote.cant_actual + detalle.cantidad)
            lote.save(update_fields=["cant_actual"])
        venta.estado = Venta.ANULADA
        venta.save(update_fields=["estado"])
        return venta
