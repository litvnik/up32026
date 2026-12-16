"""Шаблонные фильтры для форматирования чисел в русской типографике."""

from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()

NBSP = "\u00a0"


@register.filter
def ru_int(value) -> str:
    """12345 → «12 345» (разряды разделены неразрывным пробелом)."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        return value
    return f"{number:,}".replace(",", NBSP)


@register.filter
def ru_money(value) -> str:
    """12345.5 → «12 345,50»."""
    try:
        number = Decimal(value).quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        return value
    formatted = f"{number:,.2f}".replace(",", NBSP)
    return formatted.replace(".", ",")
