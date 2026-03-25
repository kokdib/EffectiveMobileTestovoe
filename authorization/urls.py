from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    RoleViewSet,
    ResourceViewSet,
    ActionViewSet,
    PermissionViewSet,
    AssignRoleView,
    AssignPermissionView,
)

router = DefaultRouter()
router.register(r'roles', RoleViewSet, basename='admin-roles')
router.register(r'resources', ResourceViewSet, basename='admin-resources')
router.register(r'actions', ActionViewSet, basename='admin-actions')
router.register(r'permissions', PermissionViewSet, basename='admin-permissions')

urlpatterns = [
    path('', include(router.urls)),
    path('users/<int:user_id>/assign-role/', AssignRoleView.as_view(), name='assign-role'),
    path('roles/<int:role_id>/assign-permission/', AssignPermissionView.as_view(), name='assign-permission'),
]
