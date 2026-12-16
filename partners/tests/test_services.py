"""Модульные тесты расчёта скидки и потребности в материале."""

from decimal import Decimal

from django.test import TestCase

from partners.models import MaterialType, ProductType
from partners.services import calculate_discount, calculate_material_quantity
from partners.tests.utils import create_reference_data


class DiscountTests(TestCase):
    def test_boundaries(self):
        """Проверяются все границы тарифной сетки."""
        cases = {
            0: 0,
            9_999: 0,
            10_000: 5,
            49_999: 5,
            50_000: 10,
            299_999: 10,
            300_000: 15,
            1_000_000: 15,
        }
        for quantity, expected in cases.items():
            with self.subTest(quantity=quantity):
                self.assertEqual(calculate_discount(quantity), expected)

    def test_invalid_values(self):
        self.assertEqual(calculate_discount(-1), 0)
        self.assertEqual(calculate_discount(1.5), 0)
        self.assertEqual(calculate_discount(None), 0)
        self.assertEqual(calculate_discount("10000"), 0)
        self.assertEqual(calculate_discount(True), 0)


class MaterialCalculationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.refs = create_reference_data()
        cls.product_type = cls.refs["product_type"]
        cls.material_type = cls.refs["material_type"]

    def test_valid_calculation(self):
        """1.5 × 0.8 × 1.15 × 100 = 138; с браком 3 % → 142.14 → 143."""
        result = calculate_material_quantity(
            self.product_type.pk,
            self.material_type.pk,
            100,
            Decimal("1.5"),
            Decimal("0.8"),
        )
        self.assertEqual(result, 143)

    def test_accepts_float_and_int_parameters(self):
        result = calculate_material_quantity(
            self.product_type.pk, self.material_type.pk, 100, 1.5, 1
        )
        # 1.5 × 1 × 1.15 × 100 = 172.5; с браком 3 % → 177.675 → 178
        self.assertEqual(result, 178)

    def test_rounding_up(self):
        """Результат всегда округляется вверх до целого."""
        material_type = MaterialType.objects.create(
            name="Стекло", unit="м²", defect_percent=Decimal("0.00")
        )
        result = calculate_material_quantity(
            self.product_type.pk, material_type.pk, 1, Decimal("1.1"), Decimal("1.1")
        )
        # 1.1 × 1.1 × 1.15 = 1.3915 → 2
        self.assertEqual(result, 2)

    def test_invalid_ids(self):
        self.assertEqual(
            calculate_material_quantity(9999, self.material_type.pk, 10, 1, 1), -1
        )
        self.assertEqual(
            calculate_material_quantity(self.product_type.pk, 9999, 10, 1, 1), -1
        )

    def test_invalid_quantity(self):
        for quantity in (0, -5, 1.5, "10", None, True):
            with self.subTest(quantity=quantity):
                self.assertEqual(
                    calculate_material_quantity(
                        self.product_type.pk, self.material_type.pk, quantity, 1, 1
                    ),
                    -1,
                )

    def test_invalid_parameters(self):
        for first, second in ((0, 1), (-1, 1), (1, 0), ("1.5", 1), (None, 1)):
            with self.subTest(first=first, second=second):
                self.assertEqual(
                    calculate_material_quantity(
                        self.product_type.pk,
                        self.material_type.pk,
                        10,
                        first,
                        second,
                    ),
                    -1,
                )

    def test_zero_defect(self):
        material_type = MaterialType.objects.create(
            name="Электроника", unit="шт", defect_percent=Decimal("0.00")
        )
        result = calculate_material_quantity(
            self.product_type.pk, material_type.pk, 2, Decimal("2"), Decimal("3")
        )
        # 2 × 3 × 1.15 × 2 = 13.8 → 14
        self.assertEqual(result, 14)
