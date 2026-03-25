from django.conf import settings
from django.db import models


class Role(models.Model):
    """Роль в системе (admin, manager, user и т.д.)."""

    name = models.CharField('Название', max_length=100)
    code = models.CharField('Код', max_length=50, unique=True)
    description = models.TextField('Описание', blank=True, default='')

    class Meta:
        db_table = 'roles'
        verbose_name = 'Роль'
        verbose_name_plural = 'Роли'

    def __str__(self):
        return self.name


class UserRole(models.Model):
    """Связь пользователя и роли (many-to-many)."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='user_roles',
        verbose_name='Пользователь',
    )
    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name='user_roles',
        verbose_name='Роль',
    )

    class Meta:
        db_table = 'user_roles'
        verbose_name = 'Роль пользователя'
        verbose_name_plural = 'Роли пользователей'
        unique_together = ('user', 'role')

    def __str__(self):
        return f'{self.user.email} — {self.role.name}'


class Resource(models.Model):
    """Ресурс системы (customers, orders и т.д.)."""

    name = models.CharField('Название', max_length=100)
    code = models.CharField('Код', max_length=50, unique=True)
    description = models.TextField('Описание', blank=True, default='')

    class Meta:
        db_table = 'resources'
        verbose_name = 'Ресурс'
        verbose_name_plural = 'Ресурсы'

    def __str__(self):
        return self.name


class Action(models.Model):
    """Действие над ресурсом (read, create, update, delete)."""

    name = models.CharField('Название', max_length=100)
    code = models.CharField('Код', max_length=50, unique=True)

    class Meta:
        db_table = 'actions'
        verbose_name = 'Действие'
        verbose_name_plural = 'Действия'

    def __str__(self):
        return self.name


class Permission(models.Model):
    """
    Правило доступа: связывает роль, ресурс и действие.
    is_allowed определяет, разрешено ли действие.
    """

    role = models.ForeignKey(
        Role,
        on_delete=models.CASCADE,
        related_name='permissions',
        verbose_name='Роль',
    )
    resource = models.ForeignKey(
        Resource,
        on_delete=models.CASCADE,
        related_name='permissions',
        verbose_name='Ресурс',
    )
    action = models.ForeignKey(
        Action,
        on_delete=models.CASCADE,
        related_name='permissions',
        verbose_name='Действие',
    )
    is_allowed = models.BooleanField('Разрешено', default=True)
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        db_table = 'permissions'
        verbose_name = 'Правило доступа'
        verbose_name_plural = 'Правила доступа'
        unique_together = ('role', 'resource', 'action')

    def __str__(self):
        status = 'разрешено' if self.is_allowed else 'запрещено'
        return f'{self.role.code}: {self.action.code} → {self.resource.code} ({status})'
