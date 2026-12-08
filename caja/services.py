from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from caja.models import Caja, Gasto
from nucleo import dinero


def caja_abierta(usuario):
    return Caja.objects.filter(usuario=usuario, estado=Caja.ABIERTA).first()


def caja_para_cobrar(usuario):
    propia = caja_abierta(usuario)
    if propia is not None:
        return propia
    abiertas = Caja.objects.filter(estado=Caja.ABIERTA).order_by("-fecha_apertura")
    if abiertas.count() == 1:
        return abiertas.first()
    return None


def abrir_caja(*, usuario, cash_in):
    if caja_abierta(usuario):
        raise ValidationError("Ya tienes una caja abierta.")
    monto = dinero(cash_in)
    if monto < 0:
        raise ValidationError("El monto base no puede ser negativo.")
    return Caja.objects.create(
        usuario=usuario,
        cash_in=monto,
        estado=Caja.ABIERTA,
        fecha_apertura=timezone.now(),
    )


def registrar_gasto(*, caja, descripcion, monto):
    if caja.estado != Caja.ABIERTA:
        raise ValidationError("La caja está cerrada.")
    valor = dinero(monto)
    if valor <= 0:
        raise ValidationError("El gasto tiene que ser mayor a cero.")
    texto = descripcion.strip()
    if not texto:
        raise ValidationError("El gasto necesita un motivo.")
    return Gasto.objects.create(
        caja=caja,
        descripcion=texto,
        monto=valor,
        fecha=timezone.now(),
    )


def efectivo_esperado(caja):
    from ventas.models import Venta

    ventas = (
        caja.ventas.filter(estado=Venta.REGISTRADA).aggregate(total=Sum("total"))["total"]
        or Decimal("0")
    )
    gastos = caja.gastos.aggregate(total=Sum("monto"))["total"] or Decimal("0")
    return dinero(caja.cash_in + ventas - gastos)


def cerrar_caja(*, caja, monto_contado):
    with transaction.atomic():
        caja = Caja.objects.select_for_update().get(pk=caja.pk)
        if caja.estado != Caja.ABIERTA:
            raise ValidationError("La caja ya está cerrada.")
        contado = dinero(monto_contado)
        if contado < 0:
            raise ValidationError("El monto contado no puede ser negativo.")
        caja.monto_contado = contado
        caja.diferencia = dinero(contado - efectivo_esperado(caja))
        caja.estado = Caja.CERRADA
        caja.fecha_cierre = timezone.now()
        caja.save()
        return caja
