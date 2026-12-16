"""Команда наполнения базы демонстрационными данными.

Запуск:
    python manage.py seed_demo
    python manage.py seed_demo --reset   # очистить и создать заново
"""

from __future__ import annotations

import random
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from partners.models import (
    Material,
    MaterialType,
    Partner,
    PartnerType,
    Product,
    ProductType,
    Sale,
)
from partners.services import calculate_discount

PARTNER_TYPES = [
    "Дилер",
    "Дистрибьютор",
    "Розничная сеть",
    "Интернет-магазин",
    "Сервисный партнёр",
]

PRODUCT_TYPES = [
    ("Настенно-потолочный светильник", Decimal("1.150")),
    ("Подвесной светильник", Decimal("1.400")),
    ("Встраиваемый светильник", Decimal("1.000")),
    ("Уличный светильник", Decimal("1.800")),
    ("Прожектор", Decimal("2.200")),
    ("Трек-система", Decimal("1.300")),
]

MATERIAL_TYPES = [
    ("Металл", "кг", Decimal("3.00")),
    ("Пластик", "кг", Decimal("5.00")),
    ("Стекло", "м²", Decimal("8.00")),
    ("Электроника", "шт", Decimal("2.00")),
    ("Краска", "л", Decimal("4.50")),
]

PRODUCTS = [
    # (тип, артикул, наименование, Вт, К, цена)
    ("Встраиваемый светильник", "LP-36-40", "Люмен Панель 36", 36, 4000, "2490.00"),
    ("Встраиваемый светильник", "LP-48-50", "Люмен Панель 48", 48, 5000, "3190.00"),
    ("Настенно-потолочный светильник", "NP-24-30", "Орион 24", 24, 3000, "1890.00"),
    ("Настенно-потолочный светильник", "NP-36-40", "Орион 36", 36, 4000, "2350.00"),
    ("Подвесной светильник", "PD-40-40", "Атлас 40", 40, 4000, "4790.00"),
    ("Подвесной светильник", "PD-60-50", "Атлас 60", 60, 5000, "6290.00"),
    ("Уличный светильник", "UL-80-50", "Стрит 80", 80, 5000, "8900.00"),
    ("Уличный светильник", "UL-120-40", "Стрит 120", 120, 4000, "12400.00"),
    ("Прожектор", "PR-150-65", "Спот 150", 150, 6500, "9700.00"),
    ("Трек-система", "TR-30-30", "Трек Лайн 30", 30, 3000, "3450.00"),
]

MATERIALS = [
    ("Металл", "Листовая сталь 08пс", "кг", "1250.000"),
    ("Металл", "Алюминиевый профиль", "кг", "860.000"),
    ("Пластик", "Поликарбонат гранулят", "кг", "430.000"),
    ("Электроника", "Светодиодный модуль", "шт", "1820.000"),
    ("Электроника", "Драйвер питания", "шт", "960.000"),
    ("Стекло", "Закалённое стекло", "м²", "310.000"),
    ("Краска", "Порошковая краска", "л", "145.000"),
]

# (тип, наименование, рейтинг, директор, телефон, email, адрес, ИНН, объём продаж)
PARTNERS = [
    ("Дилер", "ООО «Световой дом»", 87, "Смирнов Алексей Викторович",
     "+7 (495) 120-45-67", "sales@svetdom.ru", "г. Москва, ул. Ленинская, д. 12, офис 401",
     "7701234567", 412_000),
    ("Дистрибьютор", "ООО «Люмен-Опт»", 92, "Кузнецова Мария Сергеевна",
     "+7 (812) 440-22-10", "opt@lumen-opt.ru", "г. Санкт-Петербург, пр. Обуховской Обороны, д. 76",
     "7812345678", 300_000),
    ("Розничная сеть", "ООО «Городской свет»", 74, "Волков Дмитрий Андреевич",
     "+7 (383) 201-33-44", "info@gorsvet.ru", "г. Новосибирск, ул. Фрунзе, д. 88, помещение 12",
     "5401234567", 124_700),
    ("Интернет-магазин", "ИП Фёдоров", 61, "Фёдоров Игорь Петрович",
     "+7 (999) 315-08-22", "shop@fedorov-light.ru", "г. Екатеринбург, ул. Малышева, д. 51, кв. 7",
     "660123456789", 48_900),
    ("Дилер", "ООО «Мастер Света»", 68, "Соколова Анна Игоревна",
     "+7 (861) 777-12-90", "hello@mastersveta.ru", "г. Краснодар, ул. Красная, д. 155, офис 9",
     "2312345678", 9_870),
    ("Розничная сеть", "ООО «ЭлектроМир»", 55, "Морозов Сергей Николаевич",
     "+7 (846) 300-55-17", "b2b@electromir.ru", "г. Самара, ул. Ново-Садовая, д. 106, офис 305",
     "6312345678", 10_000),
    ("Дистрибьютор", "ООО «Атлас Трейд»", 80, "Белова Ольга Владимировна",
     "+7 (342) 210-66-05", "partner@atlas-trade.ru", "г. Пермь, ул. Ленина, д. 58, офис 214",
     "5912345678", 67_250),
    ("Сервисный партнёр", "ООО «Северный луч»", 45, "Тихонов Павел Юрьевич",
     "+7 (818) 450-19-70", "info@sev-luch.ru", "г. Архангельск, ул. Воскресенская, д. 20",
     "2912345678", 299_999),
    ("Интернет-магазин", "ООО «СветоПлюс»", 58, "Жукова Елена Алексеевна",
     "+7 (473) 230-88-14", "shop@svetoplus.ru", "г. Воронеж, ул. Кольцовская, д. 35, офис 11",
     "3612345678", 5_400),
    ("Дилер", "ООО «Профит Лайт»", 71, "Никитин Роман Сергеевич",
     "+7 (843) 555-20-31", "opt@profitlight.ru", "г. Казань, ул. Баумана, д. 44, офис 6",
     "1612345678", 52_000),
    # Партнёр без продаж — демонстрирует пустую историю и скидку 0 %.
    ("Дилер", "ООО «Новый Горизонт»", 30, "Ершов Кирилл Максимович",
     "+7 (401) 250-77-02", "new@gorizont-light.ru", "г. Калининград, ул. Черняховского, д. 16",
     "3912345678", 0),
]


class Command(BaseCommand):
    help = "Заполняет базу демонстрационными партнёрами, продукцией и продажами."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Удалить существующие данные подсистемы перед заполнением.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            Sale.objects.all().delete()
            Partner.objects.all().delete()
            Material.objects.all().delete()
            MaterialType.objects.all().delete()
            Product.objects.all().delete()
            ProductType.objects.all().delete()
            PartnerType.objects.all().delete()
            self.stdout.write(self.style.WARNING("Существующие данные удалены."))
        elif Partner.objects.exists():
            self.stdout.write(
                self.style.WARNING(
                    "Данные уже есть. Для повторного заполнения используйте --reset."
                )
            )
            return

        partner_types = {
            name: PartnerType.objects.get_or_create(name=name)[0]
            for name in PARTNER_TYPES
        }

        product_types = {}
        for name, coefficient in PRODUCT_TYPES:
            product_types[name] = ProductType.objects.get_or_create(
                name=name, defaults={"coefficient": coefficient}
            )[0]

        products = []
        for type_name, article, name, power, temperature, price in PRODUCTS:
            products.append(
                Product.objects.get_or_create(
                    article=article,
                    defaults={
                        "product_type": product_types[type_name],
                        "name": name,
                        "power_w": power,
                        "color_temperature_k": temperature,
                        "min_price": Decimal(price),
                        "description": "Светодиодный светильник «СветоТех».",
                    },
                )[0]
            )

        material_types = {}
        for name, unit, defect in MATERIAL_TYPES:
            material_types[name] = MaterialType.objects.get_or_create(
                name=name, defaults={"unit": unit, "defect_percent": defect}
            )[0]

        for type_name, name, _unit, stock in MATERIALS:
            Material.objects.get_or_create(
                name=name,
                defaults={
                    "material_type": material_types[type_name],
                    "stock_quantity": Decimal(stock),
                },
            )

        rng = random.Random(2026)
        today = date(2026, 12, 10)
        sale_rows = 0

        for (
            type_name, name, rating, director, phone, email, address, inn, target_total
        ) in PARTNERS:
            partner = Partner.objects.create(
                partner_type=partner_types[type_name],
                name=name,
                rating=rating,
                director_full_name=director,
                phone=phone,
                email=email,
                legal_address=address,
                inn=inn,
            )
            if target_total <= 0:
                continue

            discount = Decimal(calculate_discount(target_total))
            sales_count = rng.randint(9, 15)
            weights = [rng.randint(300, 1600) for _ in range(sales_count)]
            weight_sum = sum(weights)
            remaining = target_total

            for index, weight in enumerate(weights):
                if index == len(weights) - 1:
                    quantity = remaining
                else:
                    quantity = max(1, int(target_total * weight / weight_sum))
                    quantity = min(quantity, remaining - (len(weights) - index - 1))
                remaining -= quantity
                if quantity <= 0:
                    continue

                product = rng.choice(products)
                price = (product.min_price * (Decimal("1") - discount / Decimal("100"))).quantize(
                    Decimal("0.01")
                )
                sale_date = today - timedelta(days=rng.randint(0, 880))
                Sale.objects.create(
                    partner=partner,
                    product=product,
                    quantity=quantity,
                    unit_price=price,
                    sale_date=sale_date,
                )
                sale_rows += 1

            # Страховка: сумма продаж должна точно совпасть с целевым объёмом.
            actual = sum(sale.quantity for sale in partner.sales.all())
            if actual != target_total:
                raise RuntimeError(
                    f"Для партнёра {partner.name} получено {actual} вместо {target_total}."
                )

        user_model = get_user_model()
        if not user_model.objects.filter(username="admin").exists():
            user_model.objects.create_superuser(
                username="admin",
                email="admin@svetoteh.local",
                password="admin12345",
            )
            self.stdout.write(
                self.style.WARNING("Создан администратор: admin / admin12345 (смените пароль).")
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Готово: {Partner.objects.count()} партнёров, "
                f"{Product.objects.count()} изделий, {sale_rows} продаж."
            )
        )
