from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

from .roles import ADMIN, NO_ROLE_MESSAGE, get_role

# Действия, которые меняют данные
WRITE_ACTIONS = {'create', 'add', 'edit', 'update', 'delete', 'import', 'upload'}

# Выгрузка данных за пределы системы — только администратор
ADMIN_ONLY_ACTIONS = WRITE_ACTIONS | {'export', 'sales_export'}

# Расчёт материала доступен обеим ролям, включая POST
ALLOWED_POST_ACTIONS = {'calculator'}


class PartnersAccessMiddleware:
    """Единая серверная проверка доступа к подсистеме партнёров"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_view(self, request, view_func, view_args, view_kwargs):
        match = request.resolver_match
        if match is None or 'partners' not in match.namespaces:
            return None

        user = getattr(request, 'user', None)
        if user is None or not user.is_authenticated:
            return redirect_to_login(request.get_full_path())

        role = get_role(user)
        if role is None:
            # Повторный редирект на вход создал бы бесконечный цикл
            raise PermissionDenied(NO_ROLE_MESSAGE)

        if match.url_name in ALLOWED_POST_ACTIONS:
            return None

        unsafe_method = request.method not in ('GET', 'HEAD', 'OPTIONS')
        restricted_action = match.url_name in ADMIN_ONLY_ACTIONS

        if (unsafe_method or restricted_action) and role != ADMIN:
            raise PermissionDenied('Раздел доступен только администратору')
        return None