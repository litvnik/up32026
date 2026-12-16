"""Сервисный слой: расчёт скидки и потребности в материале.

Функции не зависят от представлений и легко покрываются модульными тестами.
"""

from __future__ import annotations

import math
from decimal import Decimal, InvalidOperation
from numbers import Real

from partners.models import MaterialType, ProductType

# Пороговые значения скидки: (минимальное количество, скидка в процентах).
# Порог 10 000 уже даёт 5 %, порог 50 000 — 10 %, порог 300 000 — 15 %.
DISCOUNT_TIERS: tuple[tuple[int, int], ...] = (
    (300_000, 15),
    (50_000, 10),
    (10_000, 5),
)


def calculate_discount(total_quantity: int) -> int:
    """Возвращает индивидуальную скидку партнёра в процентах.

    Скидка зависит от общего количества реализованной продукции:
    менее 10 000 — 0 %, от 10 000 — 5 %, от 50 000 — 10 %, от 300 000 — 15 %.
    """
    if type(total_quantity) is not int or total_quantity < 0:
        return 0
    for threshold, percent in DISCOUNT_TIERS:
        if total_quantity >= threshold:
            return percent
    return 0


def _as_decimal(value: Real | Decimal) -> Decimal:
    """Безопасно приводит вещественное число к Decimal."""
    if isinstance(value, bool) or not isinstance(value, (Real, Decimal)):
        raise ValueError("Ожидалось вещественное число.")
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError("Число должно быть конечным.")
    return result


def calculate_material_quantity(
    product_type_id: int,
    material_type_id: int,
    product_quantity: int,
    first_param: Real,
    second_param: Real,
) -> int:
    """Рассчитывает количество материала для производства продукции.

    Параметры:
        product_type_id  — идентификатор типа продукции (целое число);
        material_type_id — идентификатор типа материала (целое число);
        product_quantity — количество продукции, ед. (целое > 0);
        first_param      — первый параметр продукции (вещественное > 0);
        second_param     — второй параметр продукции (вещественное > 0).

    Возвращает целое количество материала с учётом брака либо -1, если
    переданы несуществующие идентификаторы или некорректные данные.
    """
    try:
        # Проверка типов: bool в Python является подклассом int, поэтому
        # проверяем точный тип.
        if type(product_type_id) is not int or product_type_id <= 0:
            return -1
        if type(material_type_id) is not int or material_type_id <= 0:
            return -1
        if type(product_quantity) is not int or product_quantity <= 0:
            return -1

        first = _as_decimal(first_param)
        second = _as_decimal(second_param)
        if first <= 0 or second <= 0:
            return -1

        product_type = ProductType.objects.get(pk=product_type_id)
        material_type = MaterialType.objects.get(pk=material_type_id)

        # Количество материала на одну единицу продукции.
        per_unit = first * second * product_type.coefficient
        # Общая потребность без учёта брака.
        gross = per_unit * product_quantity
        # Увеличение на долю брака материала.
        with_defect = gross * (Decimal("1") + material_type.defect_percent / Decimal("100"))

        # Округление вверх до целого количества.
        return int(math.ceil(with_defect))
    except (ProductType.DoesNotExist, MaterialType.DoesNotExist):
        return -1
    except (InvalidOperation, ValueError, TypeError, ArithmeticError, OverflowError):
        return -1
    except Exception:  # noqa: BLE001 — метод по заданию обязан вернуть -1
        return -1
