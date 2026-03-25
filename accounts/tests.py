from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from accounts.models import AuthToken

User = get_user_model()


class RegisterTests(TestCase):
    """Тесты регистрации пользователя."""

    def setUp(self):
        self.client = APIClient()
        self.url = '/api/auth/register/'

    def test_register_success(self):
        """Успешная регистрация."""
        data = {
            'email': 'newuser@example.com',
            'password': 'testpass123',
            'password_confirm': 'testpass123',
            'first_name': 'Иван',
            'last_name': 'Иванов',
            'middle_name': 'Иванович',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email='newuser@example.com').exists())

    def test_register_duplicate_email(self):
        """Регистрация с существующим email."""
        User.objects.create_user(email='exists@example.com', password='pass123')
        data = {
            'email': 'exists@example.com',
            'password': 'testpass123',
            'password_confirm': 'testpass123',
            'first_name': 'Иван',
            'last_name': 'Иванов',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_password_mismatch(self):
        """Регистрация с несовпадающими паролями."""
        data = {
            'email': 'user@example.com',
            'password': 'testpass123',
            'password_confirm': 'wrongpass',
            'first_name': 'Иван',
            'last_name': 'Иванов',
        }
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_missing_fields(self):
        """Регистрация без обязательных полей."""
        data = {'email': 'user@example.com'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_is_hashed(self):
        """Пароль сохраняется в хешированном виде."""
        data = {
            'email': 'hash@example.com',
            'password': 'testpass123',
            'password_confirm': 'testpass123',
            'first_name': 'Иван',
            'last_name': 'Иванов',
        }
        self.client.post(self.url, data, format='json')
        user = User.objects.get(email='hash@example.com')
        self.assertNotEqual(user.password, 'testpass123')
        self.assertTrue(user.check_password('testpass123'))


class LoginTests(TestCase):
    """Тесты входа в систему."""

    def setUp(self):
        self.client = APIClient()
        self.url = '/api/auth/login/'
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Тест',
            last_name='Тестов',
        )

    def test_login_success(self):
        """Успешный вход — получение токена."""
        data = {'email': 'test@example.com', 'password': 'testpass123'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('token', response.data)
        self.assertTrue(AuthToken.objects.filter(user=self.user).exists())

    def test_login_wrong_password(self):
        """Неверный пароль."""
        data = {'email': 'test@example.com', 'password': 'wrongpass'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_nonexistent_email(self):
        """Несуществующий email."""
        data = {'email': 'noone@example.com', 'password': 'testpass123'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_inactive_user(self):
        """Вход деактивированным пользователем."""
        self.user.is_active = False
        self.user.save()
        data = {'email': 'test@example.com', 'password': 'testpass123'}
        response = self.client.post(self.url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class LogoutTests(TestCase):
    """Тесты выхода из системы."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Тест',
            last_name='Тестов',
        )
        self.token = AuthToken(user=self.user)
        self.token.save()
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')

    def test_logout_success(self):
        """Успешный выход — токен удаляется."""
        response = self.client.post('/api/auth/logout/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(AuthToken.objects.filter(key=self.token.key).exists())

    def test_logout_token_invalid_after(self):
        """После logout токен становится невалидным."""
        self.client.post('/api/auth/logout/')
        response = self.client.get('/api/users/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_without_auth(self):
        """Выход без авторизации — 401."""
        self.client.credentials()
        response = self.client.post('/api/auth/logout/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class ProfileTests(TestCase):
    """Тесты профиля пользователя."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Тест',
            last_name='Тестов',
            middle_name='Тестович',
        )
        self.token = AuthToken(user=self.user)
        self.token.save()
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')

    def test_get_profile(self):
        """Получение профиля."""
        response = self.client.get('/api/users/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'test@example.com')
        self.assertEqual(response.data['first_name'], 'Тест')

    def test_update_profile(self):
        """Обновление профиля."""
        data = {'first_name': 'Новое Имя', 'last_name': 'Новая Фамилия'}
        response = self.client.patch('/api/users/me/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Новое Имя')

    def test_update_email_unique(self):
        """Обновление email — проверка уникальности."""
        User.objects.create_user(email='taken@example.com', password='pass123')
        data = {'email': 'taken@example.com'}
        response = self.client.patch('/api/users/me/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_update_password(self):
        """Смена пароля."""
        data = {'password': 'newpass456'}
        response = self.client.patch('/api/users/me/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('newpass456'))

    def test_get_profile_unauthorized(self):
        """Профиль без авторизации — 401."""
        self.client.credentials()
        response = self.client.get('/api/users/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class SoftDeleteTests(TestCase):
    """Тесты мягкого удаления аккаунта."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='delete@example.com',
            password='testpass123',
            first_name='Удалить',
            last_name='Меня',
        )
        self.token = AuthToken(user=self.user)
        self.token.save()
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')

    def test_soft_delete(self):
        """Мягкое удаление — is_active=False, запись остаётся."""
        response = self.client.delete('/api/users/me/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)
        self.assertTrue(User.objects.filter(email='delete@example.com').exists())

    def test_tokens_deleted_after_soft_delete(self):
        """Все токены удалены после soft delete."""
        self.client.delete('/api/users/me/')
        self.assertFalse(AuthToken.objects.filter(user=self.user).exists())

    def test_login_after_soft_delete(self):
        """Вход после удаления аккаунта невозможен."""
        self.client.delete('/api/users/me/')
        self.client.credentials()
        data = {'email': 'delete@example.com', 'password': 'testpass123'}
        response = self.client.post('/api/auth/login/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
