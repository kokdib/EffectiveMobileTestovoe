from rest_framework.permissions import BasePermission

from .models import Permission, UserRole


# Маппинг HTTP-метод → код действия
HTTP_METHOD_TO_ACTION = {
    'GET': 'read',
    'HEAD': 'read',
    'OPTIONS': 'read',
    'POST': 'create',
    'PUT': 'update',
    'PATCH': 'update',
    'DELETE': 'delete',
}


class RBACPermission(BasePermission):
    """
    Собственная проверка прав доступа на основе RBAC.

    View должен определить атрибут `resource_code` — код ресурса,
    к которому применяется проверка.

    Логика:
    1. Определяем resource_code из view
    2. Маппим HTTP-метод → action_code
    3. Проверяем наличие Permission для ролей пользователя
    """

    message = 'У вас нет прав для выполнения этого действия.'

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        # Получаем код ресурса из view
        resource_code = getattr(view, 'resource_code', None)
        if not resource_code:
            return False

        # Определяем действие по HTTP-методу
        action_code = HTTP_METHOD_TO_ACTION.get(request.method)
        if not action_code:
            return False

        # Проверяем наличие разрешения через роли пользователя
        has_perm = Permission.objects.filter(
            role__user_roles__user=user,
            resource__code=resource_code,
            action__code=action_code,
            is_allowed=True,
        ).exists()

        return has_perm


class IsAdminRole(BasePermission):
    """
    Проверяет, имеет ли пользователь роль 'admin'.
    Используется для ограничения доступа к админ-эндпоинтам.
    """

    message = 'Доступ только для администраторов.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        return UserRole.objects.filter(
            user=request.user,
            role__code='admin',
        ).exists()
