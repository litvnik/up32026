"""Модели подсистемы учёта партнёров производителя светотехники.

Схема приведена к третьей нормальной форме (3НФ):
* справочники типов вынесены в отдельные таблицы;
* скидка не хранится, а вычисляется по истории продаж;
* все таблицы и поля названы в единственном числе в стиле snake_case.
"""

from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.urls import reverse

# ИНН российской организации содержит 10 или 12 цифр.
inn_validator = RegexValidator(
    regex=r"^(\d{10}|\d{12})$",
    message="ИНН должен состоять из 10 или 12 цифр.",
)

# Телефон может содержать только цифры, «+», «-», «(», «)» и пробелы.
phone_validator = RegexValidator(
    regex=r"^\+?[\d\s\-()]{10,18}$",
    message="Телефон может содержать только цифры, +, -, (, ) и пробелы (10–18 символов).",
)


class PartnerType(models.Model):
    """Тип партнёра: дилер, дистрибьютор, розничная сеть и т. п."""

    name = models.CharField("Наименование типа", max_length=80, unique=True)

    class Meta:
        db_table = "partner_type"
        verbose_name = "Тип партнёра"
        verbose_name_plural = "Типы партнёров"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Partner(models.Model):
    """Партнёр производителя светотехники."""

    partner_type = models.ForeignKey(
        PartnerType,
        verbose_name="Тип партнёра",
        on_delete=models.PROTECT,
        related_name="partners",
    )
    name = models.CharField("Наименование", max_length=150)
    legal_address = models.CharField("Юридический адрес", max_length=250)
    inn = models.CharField(
        "ИНН", max_length=12, blank=True, validators=[inn_validator]
    )
    director_full_name = models.CharField("ФИО директора", max_length=150)
    phone = models.CharField(
        "Телефон", max_length=20, validators=[phone_validator]
    )
    email = models.EmailField("Email компании", blank=True)
    logo = models.ImageField("Логотип", upload_to="partners/logos/", blank=True)
    rating = models.PositiveIntegerField(
        "Рейтинг",
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Целое неотрицательное число от 0 до 100.",
    )
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    updated_at = models.DateTimeField("Дата изменения", auto_now=True)

    class Meta:
        db_table = "partner"
        verbose_name = "Партнёр"
        verbose_name_plural = "Партнёры"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("partners:edit", args=[self.pk])

    @property
    def total_sold(self) -> int:
        """Общее количество реализованной продукции за весь период работы.

        Если queryset был аннотирован полем ``sold_total``, используется
        готовое значение, чтобы не выполнять запрос на каждую карточку.
        """
        cached = self.__dict__.get("sold_total")
        if cached is not None:
            return int(cached)
        result = self.sales.aggregate(total=models.Sum("quantity"))["total"]
        return int(result or 0)

    @property
    def discount_percent(self) -> int:
        """Индивидуальная скидка партнёра, % (рассчитывается по продажам)."""
        # Импорт внутри метода исключает циклическую зависимость моделей
        # и сервисного слоя.
        from partners.services import calculate_discount

        return calculate_discount(self.total_sold)

    @property
    def initials(self) -> str:
        """Инициалы для аватара-заглушки, если логотип не загружен.

        Организационно-правовая форма (ООО, ИП и т. п.) в инициалы не входит,
        кавычки и дефисы отбрасываются: «ООО «Световой дом»» → «СД».
        """
        legal_forms = {"ООО", "ОАО", "ЗАО", "АО", "ПАО", "ИП", "НКО", "ОДО"}
        cleaned = self.name.replace("«", " ").replace("»", " ").replace('"', " ")
        words = [word.strip(" .,-") for word in cleaned.split()]
        words = [word for word in words if word]
        significant = [word for word in words if word.upper() not in legal_forms]
        if not significant:
            significant = words
        if not significant:
            return "?"
        if len(significant) == 1:
            return significant[0][:2].upper()
        return (significant[0][0] + significant[1][0]).upper()


class ProductType(models.Model):
    """Тип продукции с коэффициентом материалоёмкости."""

    name = models.CharField("Наименование типа", max_length=100, unique=True)
    coefficient = models.DecimalField(
        "Коэффициент типа продукции",
        max_digits=6,
        decimal_places=3,
        default=Decimal("1.000"),
        validators=[MinValueValidator(Decimal("0.001"))],
    )

    class Meta:
        db_table = "product_type"
        verbose_name = "Тип продукции"
        verbose_name_plural = "Типы продукции"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    """Изделие светотехники."""

    product_type = models.ForeignKey(
        ProductType,
        verbose_name="Тип продукции",
        on_delete=models.PROTECT,
        related_name="products",
    )
    article = models.CharField("Артикул", max_length=30, unique=True)
    name = models.CharField("Наименование", max_length=150)
    power_w = models.PositiveSmallIntegerField("Мощность, Вт")
    color_temperature_k = models.PositiveIntegerField("Цветовая температура, К")
    min_price = models.DecimalField(
        "Минимальная стоимость для партнёра, ₽",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    description = models.TextField("Описание", blank=True)

    class Meta:
        db_table = "product"
        verbose_name = "Продукция"
        verbose_name_plural = "Продукция"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.article} · {self.name}"


class MaterialType(models.Model):
    """Тип материала с процентом возможного брака."""

    name = models.CharField("Наименование типа", max_length=100, unique=True)
    unit = models.CharField("Единица измерения", max_length=20, default="шт")
    defect_percent = models.DecimalField(
        "Процент брака, %",
        max_digits=5,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
    )

    class Meta:
        db_table = "material_type"
        verbose_name = "Тип материала"
        verbose_name_plural = "Типы материалов"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} (брак {self.defect_percent}%)"


class Material(models.Model):
    """Материал (сырьё), используемый в производстве."""

    material_type = models.ForeignKey(
        MaterialType,
        verbose_name="Тип материала",
        on_delete=models.PROTECT,
        related_name="materials",
    )
    name = models.CharField("Наименование", max_length=150)
    stock_quantity = models.DecimalField(
        "Остаток на складе",
        max_digits=12,
        decimal_places=3,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))],
    )

    class Meta:
        db_table = "material"
        verbose_name = "Материал"
        verbose_name_plural = "Материалы"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.material_type.unit})"


class Sale(models.Model):
    """Факт реализации продукции партнёром."""

    partner = models.ForeignKey(
        Partner,
        verbose_name="Партнёр",
        on_delete=models.CASCADE,
        related_name="sales",
    )
    product = models.ForeignKey(
        Product,
        verbose_name="Продукция",
        on_delete=models.PROTECT,
        related_name="sales",
    )
    quantity = models.PositiveIntegerField(
        "Количество, ед.", validators=[MinValueValidator(1)]
    )
    unit_price = models.DecimalField(
        "Цена за единицу, ₽",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    sale_date = models.DateField("Дата продажи")

    class Meta:
        db_table = "sale"
        verbose_name = "Продажа"
        verbose_name_plural = "Продажи"
        ordering = ["-sale_date", "-id"]
        indexes = [
            models.Index(fields=["partner", "sale_date"], name="idx_sale_partner_date"),
        ]

    def __str__(self) -> str:
        return f"{self.partner.name} · {self.product.name} · {self.quantity} шт."

    @property
    def total(self) -> Decimal:
        return self.quantity * self.unit_price
