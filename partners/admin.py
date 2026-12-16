"""Административная панель для управления справочниками и данными."""

from django.contrib import admin

from partners.models import Material, MaterialType, Partner, PartnerType, Product, ProductType, Sale

admin.site.site_header = "СветоТех · панель управления"
admin.site.site_title = "СветоТех"
admin.site.index_title = "Справочники и данные подсистемы партнёров"


@admin.register(PartnerType)
class PartnerTypeAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ("name", "partner_type", "director_full_name", "phone", "rating")
    list_filter = ("partner_type", "rating")
    search_fields = ("name", "director_full_name", "inn", "email")
    readonly_fields = ("created_at", "updated_at")


@admin.register(ProductType)
class ProductTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "coefficient")
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("article", "name", "product_type", "power_w", "color_temperature_k", "min_price")
    list_filter = ("product_type", "color_temperature_k")
    search_fields = ("article", "name")


@admin.register(MaterialType)
class MaterialTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "unit", "defect_percent")
    search_fields = ("name",)


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ("name", "material_type", "unit", "stock_quantity")
    list_filter = ("material_type",)
    search_fields = ("name",)

    @admin.display(description="Единица измерения")
    def unit(self, obj):
        return obj.material_type.unit


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("partner", "product", "quantity", "unit_price", "sale_date")
    list_filter = ("sale_date", "partner")
    search_fields = ("partner__name", "product__name", "product__article")
    date_hierarchy = "sale_date"
