"""Общие тестовые данные для подсистемы учёта партнёров."""

from datetime import date
from decimal import Decimal

from partners.models import MaterialType, Partner, PartnerType, Product, ProductType, Sale


def create_reference_data():
    dealer = PartnerType.objects.create(name="Дилер")
    distributor = PartnerType.objects.create(name="Дистрибьютор")

    product_type = ProductType.objects.create(
        name="Настенно-потолочный светильник", coefficient=Decimal("1.150")
    )
    product = Product.objects.create(
        product_type=product_type,
        article="NP-36-40",
        name="Орион 36",
        power_w=36,
        color_temperature_k=4000,
        min_price=Decimal("2350.00"),
    )
    material_type = MaterialType.objects.create(
        name="Металл", unit="кг", defect_percent=Decimal("3.00")
    )
    return {
        "dealer": dealer,
        "distributor": distributor,
        "product_type": product_type,
        "product": product,
        "material_type": material_type,
    }


def create_partner(
    *,
    name: str,
    partner_type,
    director: str = "Иванов Иван Иванович",
    phone: str = "+7 (999) 123-45-67",
    email: str = "partner@example.ru",
    rating: int = 50,
    inn: str = "1900000000",
    address: str = "г. Москва, ул. Ленина, д. 1",
) -> Partner:
    return Partner.objects.create(
        partner_type=partner_type,
        name=name,
        legal_address=address,
        inn=inn,
        director_full_name=director,
        phone=phone,
        email=email,
        rating=rating,
    )


def add_sales(partner: Partner, product: Product, quantities: list[int]) -> int:
    for index, quantity in enumerate(quantities):
        Sale.objects.create(
            partner=partner,
            product=product,
            quantity=quantity,
            unit_price=Decimal("1000.00"),
            sale_date=date(2026, 1, 1 + index),
        )
    return sum(quantities)
