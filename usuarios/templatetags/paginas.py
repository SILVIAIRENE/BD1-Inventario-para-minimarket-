from django import template
from django.contrib.admin.views.main import PAGE_VAR

register = template.Library()


@register.simple_tag
def admin_pagina(cl, delta):
    return cl.get_query_string({PAGE_VAR: cl.page_num + int(delta)})


@register.simple_tag
def admin_hay_siguiente(cl):
    return cl.page_num < cl.paginator.num_pages
