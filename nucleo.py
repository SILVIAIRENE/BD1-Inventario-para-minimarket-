from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.core.paginator import EmptyPage, Paginator

TAMANO_PAGINA = 8

CENTAVO = Decimal("0.01")
MILESIMA = Decimal("0.001")


def dinero(valor):
    return Decimal(valor).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def cantidad(valor):
    return Decimal(valor).quantize(MILESIMA, rounding=ROUND_HALF_UP)


def mensaje_error(exc):
    if isinstance(exc, ValidationError) and exc.messages:
        return " ".join(exc.messages)
    return str(exc)


def paginar(request, objetos, parametro="page", tamano=TAMANO_PAGINA):
    paginador = Paginator(objetos, tamano)
    try:
        numero = int(request.GET.get(parametro, 1))
    except (TypeError, ValueError):
        numero = 1
    try:
        pagina = paginador.page(numero)
    except EmptyPage:
        pagina = paginador.page(paginador.num_pages or 1)

    def enlace(destino):
        params = request.GET.copy()
        params[parametro] = destino
        return f"?{params.urlencode()}"

    pagina.url_anterior = enlace(pagina.previous_page_number()) if pagina.has_previous() else ""
    pagina.url_siguiente = enlace(pagina.next_page_number()) if pagina.has_next() else ""
    return pagina
