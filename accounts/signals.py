from django.contrib.auth.signals import user_logged_in, user_login_failed
from django.dispatch import receiver
from django.urls import NoReverseMatch, reverse

from .models import AdminLoginLog
from .roles import ROLE_LABELS, get_role


def admin_prefix():
    try:
        return reverse('admin:index')
    except NoReverseMatch:
        return '/admin/'


def is_admin_request(request):
    """Логируем только обращения к панели управления, не к сайту"""
    return request is not None and request.path.startswith(admin_prefix())


def client_ip(request):
    forwarded = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if forwarded:
        return forwarded.split(',')[0].strip() or None
    return request.META.get('REMOTE_ADDR') or None


@receiver(user_logged_in)
def log_admin_login(sender, request, user, **kwargs):
    if not is_admin_request(request):
        return
    AdminLoginLog.objects.create(
        username=user.get_username(),
        user_id=user.pk,
        role=ROLE_LABELS.get(get_role(user), ''),
        success=True,
        ip_address=client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '')[:300],
    )


@receiver(user_login_failed)
def log_admin_login_failed(sender, credentials, request=None, **kwargs):
    if not is_admin_request(request):
        return
    AdminLoginLog.objects.create(
        username=str(credentials.get('username', ''))[:150],
        user_id=None,
        role='',
        success=False,
        ip_address=client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '')[:300],
    )