from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand

from accounts.roles import ADMIN, MANAGER, GROUP_NAMES, set_role

DEMO_USERS = (
    ('admin', 'admin12345', ADMIN, True),
    ('manager', 'manager12345', MANAGER, False),
)


class Command(BaseCommand):
    help = 'Создаёт группы ролей и пользователей admin и manager'

    def add_arguments(self, parser):
        parser.add_argument('--reset-passwords', action='store_true',
                            help='Сбросить пароли демо-пользователей')

    def handle(self, *args, **options):
        for name in GROUP_NAMES.values():
            group, created = Group.objects.get_or_create(name=name)
            if created:
                self.stdout.write(f'Создана группа: {name}')

        for username, password, role, superuser in DEMO_USERS:
            user = User.objects.filter(username=username).first()
            if user is None:
                user = User(username=username)
                user.set_password(password)
                user.save()
                self.stdout.write(self.style.SUCCESS(f'Создан пользователь {username} / {password}'))
            elif options['reset_passwords']:
                user.set_password(password)
                user.save()
                self.stdout.write(f'Пароль пользователя {username} сброшен на {password}')

            if user.is_superuser != superuser:
                user.is_superuser = superuser
                user.save(update_fields=['is_superuser'])
            set_role(user, role)

        self.stdout.write(self.style.SUCCESS('Роли настроены: admin — администратор, manager — менеджер'))