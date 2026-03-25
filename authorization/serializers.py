from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import Role, UserRole, Resource, Action, Permission

User = get_user_model()


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ['id', 'name', 'code', 'description']


class ResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Resource
        fields = ['id', 'name', 'code', 'description']


class ActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Action
        fields = ['id', 'name', 'code']


class PermissionSerializer(serializers.ModelSerializer):
    role_name = serializers.CharField(source='role.name', read_only=True)
    resource_name = serializers.CharField(source='resource.name', read_only=True)
    action_name = serializers.CharField(source='action.name', read_only=True)

    class Meta:
        model = Permission
        fields = [
            'id', 'role', 'role_name', 'resource', 'resource_name',
            'action', 'action_name', 'is_allowed', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class UserRoleSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source='user.email', read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)

    class Meta:
        model = UserRole
        fields = ['id', 'user', 'user_email', 'role', 'role_name']


class AssignRoleSerializer(serializers.Serializer):
    """Сериализатор для назначения роли пользователю."""
    role_id = serializers.IntegerField()

    def validate_role_id(self, value):
        if not Role.objects.filter(id=value).exists():
            raise serializers.ValidationError('Роль не найдена.')
        return value


class AssignPermissionSerializer(serializers.Serializer):
    """Сериализатор для назначения разрешения роли."""
    resource_id = serializers.IntegerField()
    action_id = serializers.IntegerField()
    is_allowed = serializers.BooleanField(default=True)

    def validate_resource_id(self, value):
        if not Resource.objects.filter(id=value).exists():
            raise serializers.ValidationError('Ресурс не найден.')
        return value

    def validate_action_id(self, value):
        if not Action.objects.filter(id=value).exists():
            raise serializers.ValidationError('Действие не найдено.')
        return value
