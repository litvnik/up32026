"""Представления подсистемы учёта партнёров."""
from __future__ import annotations

import csv
import io
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.db import DatabaseError
from django.db.models import DecimalField, ExpressionWrapper, F, Q, Sum
from django.db.models.functions import Coalesce
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from accounts.roles import admin_required, check_change_permission, viewer_required
from partners.forms import MaterialCalcForm, PartnerForm
from partners.models import MaterialType, Partner, PartnerType, ProductType, Sale
from partners.services import calculate_discount, calculate_material_quantity


def _partner_queryset():
    """Партнёры с посчитанным объёмом продаж (один запрос вместо N+1)."""
    return (
        Partner.objects.select_related("partner_type")
        .annotate(sold_total=Coalesce(Sum("sales__quantity"), 0))
        .order_by("-rating", "name")
    )


def _filtered_partners(request: HttpRequest):
    """Применяет поиск по наименованию/ФИО директора и фильтр по типу."""
    query = (request.GET.get("q") or "").strip()
    type_id = (request.GET.get("type") or "").strip()
    partners = _partner_queryset()
    if query:
        partners = partners.filter(
            Q(name__icontains=query) | Q(director_full_name__icontains=query)
        )
    if type_id.isdigit():
        partners = partners.filter(partner_type_id=int(type_id))
    return partners, query, type_id


@viewer_required
@require_http_methods(["GET"])
def partner_list(request: HttpRequest) -> HttpResponse:
    """Главное окно: список партнёров. Доступно администратору и менеджеру."""
    try:
        partners, query, selected_type = _filtered_partners(request)
        partner_types = PartnerType.objects.all()
        partners = list(partners)
        totals = Sale.objects.aggregate(
            revenue=Coalesce(
                Sum(
                    ExpressionWrapper(
                        F("quantity") * F("unit_price"),
                        output_field=DecimalField(max_digits=14, decimal_places=2),
                    )
                ),
                0,
                output_field=DecimalField(max_digits=14, decimal_places=2),
            )
        )
        stats = {
            "partners_total": Partner.objects.count(),
            "sold_total": Sale.objects.aggregate(total=Coalesce(Sum("quantity"), 0))["total"],
            "revenue": totals["revenue"],
        }
    except DatabaseError:
        # Приложение не завершается аварийно при ошибке БД
        messages.error(
            request,
            "Не удалось загрузить список партнёров: база данных недоступна. "
            "Проверьте подключение и повторите попытку.",
        )
        partners, partner_types, query, selected_type = [], [], "", ""
        stats = {"partners_total": 0, "sold_total": 0, "revenue": 0}

    context = {
        "partners": partners,
        "partner_types": partner_types,
        "query": query,
        "selected_type": selected_type,
        "found_count": len(partners),
        "stats": stats,
        "page_title": "Партнёры",
    }

    # Динамическое обновление списка без перезагрузки страницы
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return render(request, "partners/_partner_grid.html", context)
    return render(request, "partners/partner_list.html", context)


@admin_required
@require_http_methods(["GET", "POST"])
def partner_form(request: HttpRequest, pk: int | None = None) -> HttpResponse:
    """Добавление и редактирование партнёра. Только администратор."""
    partner = get_object_or_404(Partner, pk=pk) if pk else None
    is_edit = partner is not None

    if request.method == "POST":
        # Проверка роли непосредственно в методе изменения данных
        check_change_permission(request.user)
        form = PartnerForm(request.POST, request.FILES, instance=partner)
        if form.is_valid():
            try:
                saved = form.save()
            except DatabaseError:
                messages.error(
                    request,
                    "Не удалось сохранить данные: ошибка базы данных. "
                    "Проверьте подключение и повторите попытку.",
                )
            else:
                action = "обновлены" if is_edit else "добавлен"
                messages.success(request, f"Партнёр «{saved.name}» успешно {action}.")
                return redirect("partners:list")
    else:
        form = PartnerForm(instance=partner)

    return render(
        request,
        "partners/partner_form.html",
        {
            "form": form,
            "partner": partner,
            "is_edit": is_edit,
            "page_title": "Редактирование партнёра" if is_edit else "Новый партнёр",
        },
    )


@viewer_required
@require_http_methods(["GET"])
def partner_sales(request: HttpRequest, pk: int) -> HttpResponse:
    """История реализации продукции. Доступна администратору и менеджеру."""
    partner = get_object_or_404(
        Partner.objects.select_related("partner_type"), pk=pk
    )
    try:
        sales = list(partner.sales.select_related("product").order_by("-sale_date", "-id"))
        total_quantity = sum(sale.quantity for sale in sales)
        total_revenue = sum((sale.total for sale in sales), Decimal("0"))
    except DatabaseError:
        messages.error(
            request,
            "Не удалось загрузить историю продаж: ошибка базы данных. "
            "Повторите попытку позже.",
        )
        sales, total_quantity, total_revenue = [], 0, Decimal("0")

    return render(
        request,
        "partners/partner_sales.html",
        {
            "partner": partner,
            "sales": sales,
            "total_quantity": total_quantity,
            "total_revenue": total_revenue,
            "discount": calculate_discount(total_quantity),
            "page_title": f"История продаж · {partner.name}",
        },
    )


def _csv_response(filename: str, rows: list[list[str]]) -> HttpResponse:
    """Формирует CSV с BOM и разделителем «;» для корректного открытия в Excel."""
    buffer = io.StringIO()
    buffer.write("\ufeff")
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerows(rows)
    response = HttpResponse(buffer.getvalue(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@admin_required
@require_http_methods(["GET"])
def export_partners_csv(request: HttpRequest) -> HttpResponse:
    """Экспорт отфильтрованного списка партнёров. Только администратор."""
    try:
        partners, _, _ = _filtered_partners(request)
        rows: list[list[str]] = [
            [
                "№",
                "Тип партнёра",
                "Наименование",
                "ИНН",
                "Юридический адрес",
                "ФИО директора",
                "Телефон",
                "Email",
                "Рейтинг",
                "Продано, ед.",
                "Скидка, %",
            ]
        ]
        for index, partner in enumerate(partners, start=1):
            rows.append(
                [
                    str(index),
                    partner.partner_type.name,
                    partner.name,
                    partner.inn or "—",
                    partner.legal_address,
                    partner.director_full_name,
                    partner.phone,
                    partner.email or "—",
                    str(partner.rating),
                    str(partner.total_sold),
                    str(partner.discount_percent),
                ]
            )
        return _csv_response(f"partners_{date.today():%Y-%m-%d}.csv", rows)
    except (PermissionError, OSError):
        messages.error(
            request,
            "Не удалось сформировать файл экспорта: он открыт в другой программе "
            "или нет доступа к папке. Закройте файл и повторите попытку.",
        )
        return redirect("partners:list")
    except DatabaseError:
        messages.error(request, "Не удалось выгрузить данные: ошибка базы данных.")
        return redirect("partners:list")


@admin_required
@require_http_methods(["GET"])
def export_sales_csv(request: HttpRequest, pk: int) -> HttpResponse:
    """Экспорт истории продаж партнёра. Только администратор."""
    partner = get_object_or_404(Partner, pk=pk)
    try:
        sales = partner.sales.select_related("product").order_by("-sale_date", "-id")
        rows: list[list[str]] = [
            ["№", "Продукция", "Артикул", "Количество, ед.", "Дата продажи", "Цена, ₽", "Сумма, ₽"]
        ]
        for index, sale in enumerate(sales, start=1):
            rows.append(
                [
                    str(index),
                    sale.product.name,
                    sale.product.article,
                    str(sale.quantity),
                    sale.sale_date.strftime("%d.%m.%Y"),
                    str(sale.unit_price).replace(".", ","),
                    str(sale.total).replace(".", ","),
                ]
            )
        return _csv_response(f"sales_partner_{partner.pk}.csv", rows)
    except (PermissionError, OSError):
        messages.error(
            request,
            "Не удалось сформировать файл экспорта: проверьте доступ к папке "
            "и закройте файл, если он уже открыт.",
        )
        return redirect("partners:sales", pk=partner.pk)
    except DatabaseError:
        messages.error(request, "Не удалось выгрузить данные: ошибка базы данных.")
        return redirect("partners:sales", pk=partner.pk)


@viewer_required
@require_http_methods(["GET", "POST"])
def material_calculator(request: HttpRequest) -> HttpResponse:
    """Расчёт количества материала. Доступен обеим ролям, включая POST."""
    form = MaterialCalcForm(request.POST or None)
    result = None
    breakdown = None
    error = None

    if request.method == "POST":
        if form.is_valid():
            data = form.cleaned_data
            product_type = data["product_type"]
            material_type = data["material_type"]
            quantity = data["quantity"]
            first = data["first_param"]
            second = data["second_param"]

            value = calculate_material_quantity(
                product_type.pk, material_type.pk, quantity, first, second
            )
            if value == -1:
                error = "Ошибка расчета: проверьте корректность введенных ID и параметров."
                messages.error(request, error)
            else:
                result = value
                per_unit = first * second * product_type.coefficient
                gross = per_unit * quantity
                breakdown = {
                    "product_type": product_type,
                    "material_type": material_type,
                    "per_unit": per_unit,
                    "gross": gross,
                    "defect_percent": material_type.defect_percent,
                }
                messages.success(
                    request,
                    f"Для производства требуется {value} единиц материала "
                    f"(с учетом {material_type.defect_percent.normalize():f}% брака).",
                )
        else:
            messages.error(
                request,
                "Проверьте параметры расчёта: все поля обязательны, "
                "количество — целое положительное число, параметры больше нуля.",
            )

    return render(
        request,
        "partners/material_calculator.html",
        {
            "form": form,
            "result": result,
            "breakdown": breakdown,
            "error": error,
            "product_types": ProductType.objects.all(),
            "material_types": MaterialType.objects.all(),
            "page_title": "Расчёт материала",
        },
    )


def error_403(request: HttpRequest, exception: Exception | None = None) -> HttpResponse:
    """Страница «недостаточно прав» в фирменном оформлении."""
    return render(request, "403.html", status=403)


def error_404(request: HttpRequest, exception: Exception) -> HttpResponse:
    """Страница «не найдено» с фирменным оформлением."""
    return render(request, "404.html", status=404)


def error_500(request: HttpRequest) -> HttpResponse:
    """Страница внутренней ошибки."""
    return render(request, "500.html", status=500)