"""
URL configuration for auth_system project.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.auth_urls')),
    path('api/users/', include('accounts.user_urls')),
    path('api/admin/', include('authorization.urls')),
    path('api/mock/', include('mock_resources.urls')),
]
