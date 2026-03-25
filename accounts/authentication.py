from django.utils import timezone
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import AuthToken


class CustomTokenAuthentication(BaseAuthentication):
    """
    Собственная токен-аутентификация.
    Ожидает заголовок: Authorization: Token <key>
    """

    keyword = 'Token'

    def authenticate(self, request):
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth_header:
            return None

        parts = auth_header.split()

        if len(parts) != 2 or parts[0] != self.keyword:
            return None

        token_key = parts[1]

        try:
            token = AuthToken.objects.select_related('user').get(key=token_key)
        except AuthToken.DoesNotExist:
            raise AuthenticationFailed('Недействительный токен.')

        if token.is_expired:
            token.delete()
            raise AuthenticationFailed('Токен истёк. Пожалуйста, войдите снова.')

        if not token.user.is_active:
            raise AuthenticationFailed('Аккаунт пользователя деактивирован.')

        return (token.user, token)

    def authenticate_header(self, request):
        return self.keyword
