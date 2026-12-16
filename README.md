# СВЕТОТЕХ — подсистема учёта партнёров

Учебная практика ПМ.01. Веб-приложение на Django для учёта партнёров компании:
список с поиском и фильтром, автоматический расчёт скидки по объёму продаж,
история реализации продукции, расчёт потребности в материале, экспорт в CSV,
роли и авторизация, журнал входов в панель управления.

Интерфейс — минималистичный: белый фон, тонкие чёрные линии, чёрно-серые акценты,
тонкий шрифт, без анимаций.

## Стек

- Python 3.9
- Django 4.2.30
- SQLite (файл `db.sqlite3` создаётся при миграции)
- HTML + CSS + vanilla JS, без сборщиков и внешних зависимостей фронта

## Структура проекта

```
lighting_partners/
├── accounts/                # роли, авторизация, журнал входов
│   ├── roles.py             # роли, декораторы, миксины, проверки
│   ├── middleware.py        # единая серверная проверка доступа
│   ├── models.py            # AdminLoginLog (без внешних ключей)
│   ├── signals.py           # запись входов в админку
│   ├── admin.py             # смена ролей, журнал только для чтения
│   └── management/commands/init_roles.py
├── config/                  # settings.py, urls.py
├── partners/                # основная подсистема
│   ├── models.py, forms.py, services.py, views.py, urls.py
│   ├── migrations/
│   ├── templates/partners/  # шаблоны приложения
│   └── templatetags/        # фильтр formatting (ru_int, ru_money)
├── templates/               # base.html, 403/404/500, admin/, registration/
├── static/                  # css/style.css, js/app.js, img/
├── media/                   # загруженные логотипы (в репозиторий не входят)
├── manage.py
└── requirements.txt
```

## Быстрый запуск

### macOS / Linux

```bash
git clone git@github.com:litvnik/up32026.git
cd up32026

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

python manage.py migrate
python manage.py init_roles
python manage.py runserver
```

### Windows

```powershell
git clone https://github.com/litvnik/up32026.git
cd up32026

py -3.9 -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt

python manage.py migrate
python manage.py init_roles
python manage.py runserver
```

Сайт: <http://127.0.0.1:8000/> — откроется форма входа.
Панель управления: <http://127.0.0.1:8000/admin/>.

`makemigrations` выполнять не нужно: миграции обоих приложений лежат в репозитории.
Команда `init_roles` создаёт группы ролей и двух демо-пользователей, повторный запуск безопасен.

### Демо-данные (необязательно)

Если в репозитории есть фикстура `partners/fixtures/demo_data.json`:

```bash
python manage.py loaddata demo_data
```

Свой суперпользователь создаётся так (роль администратора присваивается автоматически):

```bash
python manage.py createsuperuser
```

## Учётные записи

| Логин | Пароль | Роль | Доступ |
|---|---|---|---|
| admin | admin12345 | Администратор | сайт + `/admin/` |
| manager | manager12345 | Менеджер | только сайт, режим просмотра |

Пароли демонстрационные. Сбросить их к исходным значениям:

```bash
python manage.py init_roles --reset-passwords
```

Сменить пароль вручную:

```bash
python manage.py changepassword admin
```

## Роли и матрица доступа

Роль хранится в группе пользователя («Администраторы» / «Менеджеры»),
отдельная таблица профилей не используется. Флаг `is_staff` синхронизируется с ролью,
поэтому менеджер не попадает в панель управления.

| Функция | Администратор | Менеджер | Не авторизован |
|---|---|---|---|
| Просмотр списка партнёров | да | да | редирект на вход |
| Поиск и фильтр по типу | да | да | нет |
| История продаж партнёра | да | да | нет |
| Расчёт материала (GET и POST) | да | да | нет |
| Добавление партнёра | да | нет: кнопка скрыта, 403 | нет |
| Редактирование партнёра | да | нет: 403 | нет |
| Экспорт CSV партнёров и продаж | да | нет: кнопка скрыта, 403 | нет |
| Справочники `/admin/` | да | нет: форма входа | форма входа |
| Просмотр журнала входов | да | нет | нет |
| Изменение журнала входов | нет, только чтение | нет | нет |
| Просмотр и смена ролей | да | нет | нет |

Проверки выполняются на трёх уровнях:

1. Шаблоны — скрытие кнопок через `{% if is_admin %}`
2. Представления — декораторы `@admin_required` / `@viewer_required`
   и `check_change_permission()` внутри обработчика POST
3. `accounts.middleware.PartnersAccessMiddleware` — любой изменяющий запрос
   и любой URL действия записи в пространстве `partners` запрещён не-администратору,
   исключение — расчёт материала

Дополнительно нельзя снять роль у последнего администратора и у суперпользователя.

## Маршруты

| URL | Имя | Назначение |
|---|---|---|
| `/` | `partners:list` | список партнёров, поиск, фильтр |
| `/partners/new/` | `partners:create` | добавление партнёра |
| `/partners/<pk>/edit/` | `partners:edit` | редактирование |
| `/partners/<pk>/sales/` | `partners:sales` | история продаж |
| `/partners/export.csv` | `partners:export` | экспорт списка |
| `/partners/<pk>/sales/export.csv` | `partners:sales_export` | экспорт истории |
| `/calculator/` | `partners:calculator` | расчёт материала |
| `/accounts/login/` | `accounts:login` | вход |
| `/accounts/logout/` | `accounts:logout` | выход (POST) |
| `/admin/` | — | панель управления |

## Журнал входов

Таблица `accounts_adminloginlog` — отдельная, без внешних ключей и связей.
Записываются только события входа в панель управления: успешный вход и отказ во входе.
Входы на сайт, просмотр страниц и изменение данных не логируются.

Поля: `username`, `user_id` (справочно), `role`, `success`, `ip_address`,
`user_agent`, `created_at`.

Смотреть: `/admin/` → «Журнал входов в админку». Записи доступны только для чтения,
создаются сигналами `user_logged_in` и `user_login_failed`.

## Ключевые настройки

В `config/settings.py` должно быть:

```python
INSTALLED_APPS = [
    ...,
    'accounts',
    'partners',
]

MIDDLEWARE = [
    ...,
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    ...,
    'accounts.middleware.PartnersAccessMiddleware',
]

TEMPLATES = [{
    ...,
    'DIRS': [BASE_DIR / 'templates'],
    'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        ...,
        'accounts.context_processors.roles',
    ]},
}]

LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'partners:list'
LOGOUT_REDIRECT_URL = 'accounts:login'

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'
```

В `config/urls.py`:

```python
urlpatterns = [
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('', include('partners.urls')),
]

handler403 = 'partners.views.error_403'
handler404 = 'partners.views.error_404'
handler500 = 'partners.views.error_500'
```

В `partners/urls.py` обязателен `app_name = 'partners'` — иначе `{% url 'partners:list' %}` не работает.

## Тесты

```bash
python manage.py test
```

## Что не хранится в репозитории

`.venv/`, `db.sqlite3`, содержимое `media/`, `.DS_Store`, кеши Python.
Поэтому после клонирования база пустая: её создают `migrate` и `init_roles`,
логотипы загружаются заново через форму партнёра.

## Частые ошибки

| Симптом | Причина и решение |
|---|---|
| `No installed app with label 'accounts'` | `accounts` не добавлен в `INSTALLED_APPS` |
| `ImportError: cannot import name 'redirect_to_login'` | импорт из `django.contrib.auth.views`, не из `django.shortcuts` |
| `Error: That port is already in use` | сервер остановлен через `Ctrl+Z` и продолжает держать порт: `kill %1` или `lsof -ti:8000 \| xargs kill -9` |
| После входа белый экран, в логе `200 0` | пустой шаблон перекрывает рабочий: проверь `templates/partners/` в корне, шаблоны приложения должны лежать в `partners/templates/partners/` |
| Бесконечные редиректы после входа | пользователю не назначена роль: `python manage.py init_roles` |
| `TypeError` на `int \| None` в Python 3.9 | первой строкой в `partners/views.py` нужен `from __future__ import annotations` |
| `no such table: accounts_adminloginlog` | не применены миграции: `python manage.py migrate` |
| Страница без стилей | `STATICFILES_DIRS` указывает на `static/`, файл — `static/css/style.css`, обнови страницу через `Ctrl+F5` |
| Логотип не загружается | не установлены `Pillow` и `MEDIA_ROOT`/`MEDIA_URL`, нет папки `media/` |

Остановка сервера — `Ctrl+C`, не `Ctrl+Z`.
