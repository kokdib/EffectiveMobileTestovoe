from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from rest_framework import status, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Role, Resource, Action, Permission, UserRole
from .permissions import IsAdminRole
from .serializers import (
    RoleSerializer,
    ResourceSerializer,
    ActionSerializer,
    PermissionSerializer,
    AssignRoleSerializer,
    AssignPermissionSerializer,
)

User = get_user_model()


class AdminMixin:
    """Миксин для ограничения доступа только администраторам."""
    permission_classes = [IsAuthenticated, IsAdminRole]


class RoleViewSet(AdminMixin, viewsets.ModelViewSet):
    """CRUD для ролей. Только для администраторов."""

    queryset = Role.objects.all()
    serializer_class = RoleSerializer


class ResourceViewSet(AdminMixin, viewsets.ModelViewSet):
    """CRUD для ресурсов. Только для администраторов."""

    queryset = Resource.objects.all()
    serializer_class = ResourceSerializer


class ActionViewSet(AdminMixin, viewsets.ModelViewSet):
    """CRUD для действий. Только для администраторов."""

    queryset = Action.objects.all()
    serializer_class = ActionSerializer


class PermissionViewSet(AdminMixin, viewsets.ModelViewSet):
    """CRUD для правил доступа. Только для администраторов."""

    queryset = Permission.objects.select_related('role', 'resource', 'action').all()
    serializer_class = PermissionSerializer


class AssignRoleView(AdminMixin, APIView):
    """
    POST /api/admin/users/{id}/assign-role/
    Назначить роль пользователю.
    Body: {"role_id": <int>}
    """

    def post(self, request, user_id):
        user = get_object_or_404(User, id=user_id)
        serializer = AssignRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        role_id = serializer.validated_data['role_id']
        role = Role.objects.get(id=role_id)

        user_role, created = UserRole.objects.get_or_create(user=user, role=role)

        if not created:
            return Response(
                {'message': f'Роль «{role.name}» уже назначена пользователю {user.email}.'},
                status=status.HTTP_200_OK,
            )

        return Response(
            {'message': f'Роль «{role.name}» назначена пользователю {user.email}.'},
            status=status.HTTP_201_CREATED,
        )

    def delete(self, request, user_id):
        """Удалить роль у пользователя."""
        user = get_object_or_404(User, id=user_id)
        serializer = AssignRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        role_id = serializer.validated_data['role_id']
        deleted, _ = UserRole.objects.filter(user=user, role_id=role_id).delete()

        if not deleted:
            return Response(
                {'error': 'У пользователя нет такой роли.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {'message': 'Роль снята с пользователя.'},
            status=status.HTTP_200_OK,
        )


class AssignPermissionView(AdminMixin, APIView):
    """
    POST /api/admin/roles/{id}/assign-permission/
    Назначить разрешение роли.
    Body: {"resource_id": <int>, "action_id": <int>, "is_allowed": true}
    """

    def post(self, request, role_id):
        role = get_object_or_404(Role, id=role_id)
        serializer = AssignPermissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        perm, created = Permission.objects.get_or_create(
            role=role,
            resource_id=serializer.validated_data['resource_id'],
            action_id=serializer.validated_data['action_id'],
            defaults={'is_allowed': serializer.validated_data['is_allowed']},
        )

        if not created:
            perm.is_allowed = serializer.validated_data['is_allowed']
            perm.save(update_fields=['is_allowed', 'updated_at'])
            return Response(
                {'message': 'Правило доступа обновлено.', 'permission_id': perm.id},
                status=status.HTTP_200_OK,
            )

        return Response(
            {'message': 'Правило доступа создано.', 'permission_id': perm.id},
            status=status.HTTP_201_CREATED,
        )
