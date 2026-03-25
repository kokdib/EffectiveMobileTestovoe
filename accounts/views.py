from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AuthToken
from .serializers import (
    RegisterSerializer,
    LoginSerializer,
    UserProfileSerializer,
    UpdateProfileSerializer,
)

User = get_user_model()


class RegisterView(APIView):
    """POST /api/auth/register/ — Регистрация нового пользователя."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                'message': 'Пользователь успешно зарегистрирован.',
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'middle_name': user.middle_name,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """POST /api/auth/login/ — Вход в систему."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email'].lower()
        password = serializer.validated_data['password']

        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            return Response(
                {'error': 'Неверный email или пароль.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {'error': 'Аккаунт деактивирован.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.check_password(password):
            return Response(
                {'error': 'Неверный email или пароль.'},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # Создаём новый токен
        token = AuthToken(user=user)
        token.save()

        return Response(
            {
                'message': 'Вход выполнен успешно.',
                'token': token.key,
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'middle_name': user.middle_name,
                },
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    """POST /api/auth/logout/ — Выход из системы."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        # request.auth — это объект AuthToken, установленный в CustomTokenAuthentication
        if request.auth and isinstance(request.auth, AuthToken):
            request.auth.delete()

        return Response(
            {'message': 'Выход выполнен успешно.'},
            status=status.HTTP_200_OK,
        )


class UserProfileView(APIView):
    """
    GET  /api/users/me/ — Получить профиль текущего пользователя.
    PATCH /api/users/me/ — Обновить профиль.
    DELETE /api/users/me/ — Мягкое удаление аккаунта.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        serializer = UpdateProfileSerializer(
            request.user,
            data=request.data,
            partial=True,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            UserProfileSerializer(user).data,
            status=status.HTTP_200_OK,
        )

    def delete(self, request):
        user = request.user
        # Мягкое удаление
        user.is_active = False
        user.save(update_fields=['is_active'])

        # Удаляем все токены пользователя (logout)
        AuthToken.objects.filter(user=user).delete()

        return Response(
            {'message': 'Аккаунт успешно деактивирован.'},
            status=status.HTTP_204_NO_CONTENT,
        )
