from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserChangeForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db.models import Q

from .models import AdminLoginLog
from .roles import ADMIN, MANAGER, GROUP_NAMES, ROLE_CHOICES, ROLE_LABELS, get_role, set_role


class RoleUserChangeForm(UserChangeForm):
    """Выпадающий список роли прямо в карточке пользователя"""

    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        label='Роль',
        help_text='Администратор — полный доступ, менеджер — только просмотр',
    )

    class Meta(UserChangeForm.Meta):
        model = User
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields['role'].initial = get_role(self.instance) or MANAGER

    def clean_role(self):
        role = self.cleaned_data['role']
        if not self.instance.pk:
            return role

        if self.instance.is_superuser and role != ADMIN:
            raise ValidationError('Суперпользователю нельзя назначить роль менеджера')

        if role != ADMIN and get_role(self.instance) == ADMIN:
            others = User.objects.filter(is_active=True).exclude(pk=self.instance.pk).filter(
                Q(is_superuser=True) | Q(groups__name=GROUP_NAMES[ADMIN])
            ).distinct().count()
            if others == 0:
                raise ValidationError('Нельзя снять роль у последнего администратора')
        return role

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit and user.pk:
            set_role(user, self.cleaned_data['role'])
        return user


admin.site.unregister(User)


@admin.register(User)
class RoleUserAdmin(UserAdmin):
    form = RoleUserChangeForm
    list_display = ('username', 'email', 'role_display', 'is_active', 'last_login')
    list_filter = ('groups', 'is_active')
    fieldsets = UserAdmin.fieldsets + (
        ('Роль в системе', {'fields': ('role',)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('groups')

    @admin.display(description='Роль')
    def role_display(self, obj):
        return ROLE_LABELS.get(get_role(obj), '—')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change:
            set_role(obj, MANAGER)


@admin.register(AdminLoginLog)
class AdminLoginLogAdmin(admin.ModelAdmin):
    """Журнал только для чтения: записи создаёт система"""

    list_display = ('created_at', 'username', 'role', 'result', 'ip_address')
    list_filter = ('success', 'role')
    search_fields = ('username', 'ip_address')
    date_hierarchy = 'created_at'
    actions = None
    readonly_fields = [field.name for field in AdminLoginLog._meta.fields]

    @admin.display(description='Результат')
    def result(self, obj):
        return 'Вход выполнен' if obj.success else 'Отказ во входе'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False