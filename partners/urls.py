"""Маршруты подсистемы учёта партнёров."""

from django.contrib import admin
from django.urls import include, path

from . import views

app_name = "partners"

urlpatterns = [
    path("", views.partner_list, name="list"),
    path("partners/new/", views.partner_form, name="create"),
    path("partners/<int:pk>/edit/", views.partner_form, name="edit"),
    path("partners/<int:pk>/sales/", views.partner_sales, name="sales"),
    path("partners/export.csv", views.export_partners_csv, name="export"),
    path("partners/<int:pk>/sales/export.csv", views.export_sales_csv, name="sales_export"),
    path("calculator/", views.material_calculator, name="calculator"),
]