from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status

from accounts.models import AuthToken
from authorization.models import Role, UserRole, Resource, Action, Permission

User = get_user_model()


class BaseAuthTestCase(TestCase):
    """Базовый класс с хелперами для авторизационных тестов."""

    def setUp(self):
        self.client = APIClient()

        # Создаём роли
        self.admin_role = Role.objects.create(name='Администратор', code='admin')
        self.manager_role = Role.objects.create(name='Менеджер', code='manager')
        self.user_role = Role.objects.create(name='Пользователь', code='user')

        # Создаём ресурсы
        self.customers = Resource.objects.create(name='Клиенты', code='customers')
        self.orders = Resource.objects.create(name='Заказы', code='orders')
        self.documents = Resource.objects.create(name='Документы', code='documents')
        self.reports = Resource.objects.create(name='Отчёты', code='reports')

        # Создаём действия
        self.read = Action.objects.create(name='Чтение', code='read')
        self.create = Action.objects.create(name='Создание', code='create')
        self.update = Action.objects.create(name='Обновление', code='update')
        self.delete = Action.objects.create(name='Удаление', code='delete')

        # Создаём пользователей
        self.admin_user = User.objects.create_user(
            email='admin@test.com', password='admin123',
            first_name='Админ', last_name='Тест',
        )
        self.manager_user = User.objects.create_user(
            email='manager@test.com', password='manager123',
            first_name='Менеджер', last_name='Тест',
        )
        self.regular_user = User.objects.create_user(
            email='user@test.com', password='user123',
            first_name='Юзер', last_name='Тест',
        )

        # Назначаем роли
        UserRole.objects.create(user=self.admin_user, role=self.admin_role)
        UserRole.objects.create(user=self.manager_user, role=self.manager_role)
        UserRole.objects.create(user=self.regular_user, role=self.user_role)

        # Permissions: admin — всё, manager — read customers, user — ничего
        for res in [self.customers, self.orders, self.documents, self.reports]:
            for act in [self.read, self.create, self.update, self.delete]:
                Permission.objects.create(
                    role=self.admin_role, resource=res, action=act, is_allowed=True
                )

        Permission.objects.create(
            role=self.manager_role, resource=self.customers, action=self.read, is_allowed=True
        )
        Permission.objects.create(
            role=self.user_role, resource=self.customers, action=self.read, is_allowed=True
        )

    def _get_token(self, user):
        token = AuthToken(user=user)
        token.save()
        return token.key

    def _auth(self, user):
        token = self._get_token(user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')


class RBACPermissionTests(BaseAuthTestCase):
    """Тесты RBAC-проверки доступа на mock-ресурсах."""

    def test_unauthorized_returns_401(self):
        """Запрос без токена → 401."""
        response = self.client.get('/api/mock/customers/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_can_read_all_resources(self):
        """Админ имеет доступ ко всем ресурсам."""
        self._auth(self.admin_user)
        for url in ['/api/mock/customers/', '/api/mock/orders/',
                    '/api/mock/documents/', '/api/mock/reports/']:
            response = self.client.get(url)
            self.assertEqual(response.status_code, status.HTTP_200_OK, f'Fail on {url}')

    def test_admin_can_create(self):
        """Админ может создавать (POST) ресурсы."""
        self._auth(self.admin_user)
        response = self.client.post('/api/mock/customers/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_manager_can_read_customers(self):
        """Менеджер может читать клиентов."""
        self._auth(self.manager_user)
        response = self.client.get('/api/mock/customers/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_manager_cannot_create_customers(self):
        """Менеджер не может создавать клиентов (нет права create)."""
        self._auth(self.manager_user)
        response = self.client.post('/api/mock/customers/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_cannot_read_orders(self):
        """Менеджер не может читать заказы (нет права)."""
        self._auth(self.manager_user)
        response = self.client.get('/api/mock/orders/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_can_read_customers(self):
        """Обычный пользователь может читать клиентов."""
        self._auth(self.regular_user)
        response = self.client.get('/api/mock/customers/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_cannot_read_documents(self):
        """Обычный пользователь не может читать документы."""
        self._auth(self.regular_user)
        response = self.client.get('/api/mock/documents/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_cannot_create_customers(self):
        """Обычный пользователь не может создавать клиентов."""
        self._auth(self.regular_user)
        response = self.client.post('/api/mock/customers/', {}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class AdminAPITests(BaseAuthTestCase):
    """Тесты администраторского API."""

    def test_admin_can_list_roles(self):
        """Админ может просматривать роли."""
        self._auth(self.admin_user)
        response = self.client.get('/api/admin/roles/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_create_role(self):
        """Админ может создавать роли."""
        self._auth(self.admin_user)
        data = {'name': 'Новая роль', 'code': 'new_role', 'description': 'Тестовая'}
        response = self.client.post('/api/admin/roles/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Role.objects.filter(code='new_role').exists())

    def test_admin_can_update_role(self):
        """Админ может обновлять роли."""
        self._auth(self.admin_user)
        data = {'name': 'Обновлённое имя'}
        response = self.client.patch(f'/api/admin/roles/{self.user_role.id}/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user_role.refresh_from_db()
        self.assertEqual(self.user_role.name, 'Обновлённое имя')

    def test_admin_can_delete_role(self):
        """Админ может удалять роли."""
        self._auth(self.admin_user)
        response = self.client.delete(f'/api/admin/roles/{self.user_role.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_admin_can_list_resources(self):
        """Админ может просматривать ресурсы."""
        self._auth(self.admin_user)
        response = self.client.get('/api/admin/resources/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_list_actions(self):
        """Админ может просматривать действия."""
        self._auth(self.admin_user)
        response = self.client.get('/api/admin/actions/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_list_permissions(self):
        """Админ может просматривать правила доступа."""
        self._auth(self.admin_user)
        response = self.client.get('/api/admin/permissions/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_non_admin_cannot_access_admin_api(self):
        """Не-админ не может использовать Admin API."""
        self._auth(self.regular_user)
        response = self.client.get('/api/admin/roles/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_manager_cannot_access_admin_api(self):
        """Менеджер не может использовать Admin API."""
        self._auth(self.manager_user)
        response = self.client.get('/api/admin/roles/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_cannot_access_admin_api(self):
        """Неавторизованный не может использовать Admin API."""
        response = self.client.get('/api/admin/roles/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_assign_role_to_user(self):
        """Назначение роли пользователю."""
        self._auth(self.admin_user)
        data = {'role_id': self.admin_role.id}
        response = self.client.post(
            f'/api/admin/users/{self.regular_user.id}/assign-role/', data, format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            UserRole.objects.filter(user=self.regular_user, role=self.admin_role).exists()
        )

    def test_assign_permission_to_role(self):
        """Назначение разрешения роли."""
        self._auth(self.admin_user)
        data = {
            'resource_id': self.documents.id,
            'action_id': self.read.id,
            'is_allowed': True,
        }
        response = self.client.post(
            f'/api/admin/roles/{self.user_role.id}/assign-permission/', data, format='json'
        )
        self.assertIn(response.status_code, [status.HTTP_200_OK, status.HTTP_201_CREATED])
        self.assertTrue(
            Permission.objects.filter(
                role=self.user_role, resource=self.documents, action=self.read, is_allowed=True
            ).exists()
        )


class DynamicPermissionTests(BaseAuthTestCase):
    """Тесты динамического изменения прав."""

    def test_adding_permission_grants_access(self):
        """Добавление разрешения даёт доступ."""
        self._auth(self.regular_user)

        # Сначала нет доступа к documents
        response = self.client.get('/api/mock/documents/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Добавляем разрешение
        Permission.objects.create(
            role=self.user_role, resource=self.documents, action=self.read, is_allowed=True
        )

        # Теперь есть доступ
        response = self.client.get('/api/mock/documents/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_removing_permission_revokes_access(self):
        """Удаление разрешения отзывает доступ."""
        self._auth(self.regular_user)

        # Сначала есть доступ к customers
        response = self.client.get('/api/mock/customers/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Удаляем разрешение
        Permission.objects.filter(
            role=self.user_role, resource=self.customers, action=self.read
        ).delete()

        # Теперь нет доступа
        response = self.client.get('/api/mock/customers/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_adding_role_grants_access(self):
        """Назначение новой роли даёт дополнительные права."""
        self._auth(self.regular_user)

        # Сначала нет доступа к orders через user role
        response = self.client.get('/api/mock/orders/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        # Назначаем роль manager (у которой есть read customers, но не orders)
        # Добавляем permission на orders для manager
        Permission.objects.create(
            role=self.manager_role, resource=self.orders, action=self.read, is_allowed=True
        )
        UserRole.objects.create(user=self.regular_user, role=self.manager_role)

        # Теперь есть доступ
        response = self.client.get('/api/mock/orders/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
