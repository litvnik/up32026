"""Формы приложения: карточка партнёра и калькулятор материала."""

from __future__ import annotations

import re
from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from partners.models import MaterialType, Partner, ProductType

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-zА-Яа-я]{2,}$")


class PartnerForm(forms.ModelForm):
    """Форма добавления и редактирования партнёра.

    Все обязательные поля проверяются до записи в базу. Сообщения об ошибках
    конкретные: пользователь видит, какое поле и как нужно исправить.
    """

    class Meta:
        model = Partner
        fields = [
            "name",
            "partner_type",
            "rating",
            "legal_address",
            "director_full_name",
            "phone",
            "email",
            "inn",
            "logo",
        ]
        widgets = {
            "name": forms.TextInput(
                attrs={"placeholder": "ООО «Световой дом»", "autofocus": True}
            ),
            "partner_type": forms.Select(),
            "rating": forms.NumberInput(attrs={"min": 0, "max": 100, "step": 1}),
            "legal_address": forms.TextInput(
                attrs={"placeholder": "г. Москва, ул. Ленина, д. 10, офис 5"}
            ),
            "director_full_name": forms.TextInput(
                attrs={"placeholder": "Иванов Иван Иванович"}
            ),
            "phone": forms.TextInput(attrs={"placeholder": "+7 (999) 123-45-67"}),
            "email": forms.EmailInput(attrs={"placeholder": "partner@example.ru"}),
            "inn": forms.TextInput(attrs={"placeholder": "1900000000"}),
            "logo": forms.ClearableFileInput(
                attrs={"accept": "image/*", "aria-label": "Логотип партнёра"}
            ),
        }
        error_messages = {
            "name": {"required": "Укажите наименование партнёра."},
            "partner_type": {"required": "Выберите тип партнёра из списка."},
            "legal_address": {"required": "Укажите юридический адрес."},
            "director_full_name": {"required": "Укажите ФИО директора."},
            "phone": {"required": "Укажите телефон компании."},
            "rating": {
                "required": "Укажите рейтинг партнёра.",
                "invalid": "Рейтинг должен быть целым числом, например 5.",
                "min_value": "Рейтинг не может быть отрицательным.",
                "max_value": "Рейтинг не может превышать 100.",
            },
            "email": {
                "invalid": "Email должен быть в формате name@domain.ru: содержать «@» и домен."
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Единый класс оформления для всех полей.
        for name, field in self.fields.items():
            css = "input input--file" if name == "logo" else "input"
            if isinstance(field.widget, forms.Select):
                css = "input select"
            field.widget.attrs["class"] = css
        self.fields["partner_type"].empty_label = "— выберите тип —"
        self.fields["rating"].help_text = "Целое число от 0 до 100."
        self.fields["email"].help_text = "Необязательно. Например, partner@example.ru."
        self.fields["inn"].help_text = "Необязательно. 10 или 12 цифр."
        self.fields["logo"].help_text = "Необязательно. PNG, JPG или SVG, до 2 МБ."

    def clean_name(self) -> str:
        name = (self.cleaned_data.get("name") or "").strip()
        if len(name) < 2:
            raise ValidationError("Наименование должно содержать не менее 2 символов.")
        return name

    def clean_rating(self) -> int:
        """Рейтинг — целое неотрицательное число."""
        value = self.cleaned_data.get("rating")
        try:
            rating = int(value)
        except (TypeError, ValueError):
            raise ValidationError("Рейтинг должен быть целым числом, например 5.") from None
        if rating < 0:
            raise ValidationError("Рейтинг не может быть отрицательным.")
        if rating > 100:
            raise ValidationError("Рейтинг не может превышать 100.")
        return rating

    def clean_phone(self) -> str:
        phone = (self.cleaned_data.get("phone") or "").strip()
        if not re.fullmatch(r"\+?[\d\s\-()]{10,18}", phone):
            raise ValidationError(
                "Телефон может содержать только цифры, +, -, (, ) и пробелы. "
                "Пример: +7 (999) 123-45-67."
            )
        return phone

    def clean_email(self) -> str:
        email = (self.cleaned_data.get("email") or "").strip()
        if email and not EMAIL_RE.match(email):
            raise ValidationError(
                "Email должен быть в формате name@domain.ru: содержать «@» и домен."
            )
        return email.lower()

    def clean_logo(self):
        logo = self.cleaned_data.get("logo")
        if logo and hasattr(logo, "size") and logo.size > 2 * 1024 * 1024:
            raise ValidationError("Размер логотипа не должен превышать 2 МБ.")
        return logo


class IdModelChoiceField(forms.ModelChoiceField):
    """Выпадающий список, в котором рядом с названием показан ID записи."""

    def label_from_instance(self, obj) -> str:  # noqa: ANN001
        return f"ID {obj.pk} · {obj.name}"


class ProductTypeChoiceField(IdModelChoiceField):
    def label_from_instance(self, obj: ProductType) -> str:
        return f"ID {obj.pk} · {obj.name} (коэф. {obj.coefficient})"


class MaterialTypeChoiceField(IdModelChoiceField):
    def label_from_instance(self, obj: MaterialType) -> str:
        return f"ID {obj.pk} · {obj.name} (брак {obj.defect_percent}%)"


class MaterialCalcForm(forms.Form):
    """Форма вызова метода расчёта потребности в материале."""

    product_type = ProductTypeChoiceField(
        queryset=ProductType.objects.all(),
        label="Тип продукции",
        empty_label="— выберите тип продукции —",
        error_messages={"required": "Выберите тип продукции."},
    )
    material_type = MaterialTypeChoiceField(
        queryset=MaterialType.objects.all(),
        label="Тип материала",
        empty_label="— выберите тип материала —",
        error_messages={"required": "Выберите тип материала."},
    )
    quantity = forms.IntegerField(
        label="Количество продукции, ед.",
        min_value=1,
        max_value=1_000_000,
        initial=100,
        error_messages={
            "required": "Укажите количество продукции.",
            "invalid": "Количество должно быть целым положительным числом.",
            "min_value": "Количество должно быть не меньше 1.",
            "max_value": "Количество не должно превышать 1 000 000.",
        },
    )
    first_param = forms.DecimalField(
        label="Параметр продукции № 1",
        min_value=Decimal("0.001"),
        max_digits=10,
        decimal_places=3,
        initial=Decimal("1.500"),
        error_messages={
            "required": "Укажите первый параметр продукции.",
            "invalid": "Параметр должен быть положительным числом, например 1.5.",
            "min_value": "Параметр должен быть больше нуля.",
        },
    )
    second_param = forms.DecimalField(
        label="Параметр продукции № 2",
        min_value=Decimal("0.001"),
        max_digits=10,
        decimal_places=3,
        initial=Decimal("0.800"),
        error_messages={
            "required": "Укажите второй параметр продукции.",
            "invalid": "Параметр должен быть положительным числом, например 0.8.",
            "min_value": "Параметр должен быть больше нуля.",
        },
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "input"
