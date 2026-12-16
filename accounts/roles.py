from functools import wraps

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import Group
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

ADMIN = 'admin'
MANAGER = 'manager'

ROLE_CHOICES = (
    (ADMIN, 'Администратор'),
    (MANAGER, 'Менеджер'),
)

ROLE_LABELS = dict(ROLE_CHOICES)

# Роль хранится в группе пользователя, отдельная таблица профилей не нужна
GROUP_NAMES = {
    ADMIN: 'Администраторы',
    MANAGER: 'Менеджеры',
}

NO_ROLE_MESSAGE = 'Учётной записи не назначена роль. Обратитесь к администратору'


def get_role(user):
    """Возвращает роль пользователя: admin, manager или None"""
    if user is None or not getattr(user, 'is_authenticated', False):
        return None
    if user.is_superuser:
        return ADMIN

    cached = getattr(user, '_role_cache', None)
    if cached is None:
        names = set(user.groups.values_list('name', flat=True))
        cached = ''
        if GROUP_NAMES[ADMIN] in names:
            cached = ADMIN
        elif GROUP_NAMES[MANAGER] in names:
            cached = MANAGER
        user._role_cache = cached
    return cached or None


def set_role(user, role):
    """Назначает роль: меняет группу и доступ в админку"""
    group, _ = Group.objects.get_or_create(name=GROUP_NAMES[role])
    user.groups.set([group])
    user.is_staff = role == ADMIN
    user.save(update_fields=['is_staff'])
    user._role_cache = None


def is_admin(user):
    return get_role(user) == ADMIN


def can_change_data(user):
    """Изменять данные разрешено только администратору"""
    return is_admin(user)


def check_change_permission(user):
    """Точечная проверка внутри методов изменения данных"""
    if not can_change_data(user):
        raise PermissionDenied('Изменение данных доступно только администратору')


def deny_or_login(request):
    """Анонима отправляем на вход, авторизованному без роли даём 403"""
    if request.user.is_authenticated:
        raise PermissionDenied(NO_ROLE_MESSAGE)
    return redirect_to_login(request.get_full_path())


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Миксин для классов представлений: доступ по списку ролей"""
    allowed_roles = ()

    def test_func(self):
        return get_role(self.request.user) in self.allowed_roles

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied('Недостаточно прав для этой операции')
        return super().handle_no_permission()


class AdminRequiredMixin(RoleRequiredMixin):
    allowed_roles = (ADMIN,)


class ViewerRequiredMixin(RoleRequiredMixin):
    allowed_roles = (ADMIN, MANAGER)


def role_required(*roles):
    """Декоратор для функций представлений"""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            role = get_role(request.user)
            if role is None:
                return deny_or_login(request)
            if role not in roles:
                raise PermissionDenied('Недостаточно прав для этой операции')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


admin_required = role_required(ADMIN)
viewer_required = role_required(ADMIN, MANAGER)