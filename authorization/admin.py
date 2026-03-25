from django.contrib import admin
from .models import Role, UserRole, Resource, Action, Permission


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'description')


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ('user', 'role')


@admin.register(Resource)
class ResourceAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'description')


@admin.register(Action)
class ActionAdmin(admin.ModelAdmin):
    list_display = ('name', 'code')


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ('role', 'resource', 'action', 'is_allowed')
    list_filter = ('role', 'is_allowed')
