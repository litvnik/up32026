"""Корневая маршрутизация проекта"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('', include('partners.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Страницы ошибок с фирменным оформлением.
handler403 = "partners.views.error_403"
handler404 = "partners.views.error_404"
handler500 = "partners.views.error_500"
