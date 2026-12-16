"""
Настройки Django-проекта «СветоТех · Партнёры».

Подсистема учёта партнёров производителя светотехники.
Учебная практика, ПМ.01, специальность 09.02.07.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# В учебном проекте ключ задаётся переменной окружения, иначе используется
# отладочное значение. В промышленной эксплуатации ключ обязательно скрывают.
SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-uchebnaya-praktika-svetoteh-partnery-2026",
)

DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

# Сервер предпросмотра обращается к приложению по внутреннему адресу,
# поэтому в учебном режиме разрешаем любые хосты.
ALLOWED_HOSTS = ["*"] if DEBUG else os.environ.get("DJANGO_ALLOWED_HOSTS", "").split(",")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    'accounts',
    "partners",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "accounts.middleware.PartnersAccessMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "accounts.context_processors.roles",
            ],
        },
    },
]

LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'partners:list'
LOGOUT_REDIRECT_URL = 'accounts:login'

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Moscow"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Разрешаем встраивание интерфейса в iframe предпросмотра (same-origin).
X_FRAME_OPTIONS = "SAMEORIGIN"

# Дополнительные доверенные источники для CSRF (при необходимости задаются
# переменной окружения, например при запуске за прокси).
CSRF_TRUSTED_ORIGINS = [
    origin
    for origin in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if origin
]

# Сообщения оформляются с заголовком и пиктограммой на стороне шаблона.
MESSAGE_STORAGE = "django.contrib.messages.storage.session.SessionStorage"
