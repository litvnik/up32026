from django.db import models


class AdminLoginLog(models.Model):
    """Журнал входов в админку: отдельная таблица без внешних ключей"""

    username = models.CharField('Логин', max_length=150)
    user_id = models.PositiveIntegerField('ID пользователя', null=True, blank=True)
    role = models.CharField('Роль', max_length=20, blank=True)
    success = models.BooleanField('Вход выполнен', default=True)
    ip_address = models.GenericIPAddressField('IP-адрес', null=True, blank=True)
    user_agent = models.CharField('Браузер', max_length=300, blank=True)
    created_at = models.DateTimeField('Дата и время', auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'запись журнала входов'
        verbose_name_plural = 'Журнал входов в админку'
        ordering = ('-created_at',)

    def __str__(self):
        state = 'вход' if self.success else 'отказ'
        return f'{self.username} — {state} — {self.created_at:%d.%m.%Y %H:%M}'