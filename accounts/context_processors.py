from .roles import ADMIN, MANAGER, ROLE_LABELS, get_role


def roles(request):
    """Роль доступна во всех шаблонах: скрытие кнопок и подписи"""
    role = get_role(getattr(request, 'user', None))
    return {
        'user_role': role,
        'user_role_label': ROLE_LABELS.get(role, 'Гость'),
        'is_admin': role == ADMIN,
        'is_manager': role == MANAGER,
        'can_change_partners': role == ADMIN,
    }