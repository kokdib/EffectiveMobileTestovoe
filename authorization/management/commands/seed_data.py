from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from authorization.models import Role, UserRole, Resource, Action, Permission

User = get_user_model()


class Command(BaseCommand):
    help = 'Создание тестовых данных для демонстрации системы авторизации'

    def handle(self, *args, **options):
        self.stdout.write('Создание тестовых данных...\n')

        # ========== Роли ==========
        roles_data = [
            {'name': 'Администратор', 'code': 'admin', 'description': 'Полный доступ ко всем ресурсам и функциям системы'},
            {'name': 'Менеджер', 'code': 'manager', 'description': 'Доступ к клиентам, заказам и документам'},
            {'name': 'Пользователь', 'code': 'user', 'description': 'Базовый доступ на чтение'},
            {'name': 'Аналитик', 'code': 'analyst', 'description': 'Доступ к отчётам и аналитике'},
        ]
        roles = {}
        for data in roles_data:
            role, created = Role.objects.get_or_create(code=data['code'], defaults=data)
            roles[data['code']] = role
            status = 'создана' if created else 'уже существует'
            self.stdout.write(f'  Роль «{role.name}» — {status}')

        # ========== Ресурсы ==========
        resources_data = [
            {'name': 'Клиенты', 'code': 'customers', 'description': 'Управление клиентской базой'},
            {'name': 'Заказы', 'code': 'orders', 'description': 'Управление заказами'},
            {'name': 'Документы', 'code': 'documents', 'description': 'Управление документами'},
            {'name': 'Отчёты', 'code': 'reports', 'description': 'Просмотр и генерация отчётов'},
        ]
        resources = {}
        for data in resources_data:
            resource, created = Resource.objects.get_or_create(code=data['code'], defaults=data)
            resources[data['code']] = resource
            status = 'создан' if created else 'уже существует'
            self.stdout.write(f'  Ресурс «{resource.name}» — {status}')

        # ========== Действия ==========
        actions_data = [
            {'name': 'Чтение', 'code': 'read'},
            {'name': 'Создание', 'code': 'create'},
            {'name': 'Обновление', 'code': 'update'},
            {'name': 'Удаление', 'code': 'delete'},
        ]
        actions = {}
        for data in actions_data:
            action, created = Action.objects.get_or_create(code=data['code'], defaults=data)
            actions[data['code']] = action
            status = 'создано' if created else 'уже существует'
            self.stdout.write(f'  Действие «{action.name}» — {status}')

        # ========== Пользователи ==========
        users_data = [
            {
                'email': 'admin@example.com',
                'password': 'admin123',
                'first_name': 'Админ',
                'last_name': 'Админов',
                'middle_name': 'Админович',
                'is_staff': True,
            },
            {
                'email': 'manager@example.com',
                'password': 'manager123',
                'first_name': 'Менеджер',
                'last_name': 'Менеджеров',
                'middle_name': 'Менеджерович',
            },
            {
                'email': 'user@example.com',
                'password': 'user123',
                'first_name': 'Пользователь',
                'last_name': 'Пользователев',
                'middle_name': 'Пользователевич',
            },
            {
                'email': 'analyst@example.com',
                'password': 'analyst123',
                'first_name': 'Аналитик',
                'last_name': 'Аналитиков',
                'middle_name': 'Аналитикович',
            },
        ]
        users = {}
        for data in users_data:
            email = data['email']
            password = data.pop('password')
            user, created = User.objects.get_or_create(email=email, defaults=data)
            if created:
                user.set_password(password)
                user.save()
            users[email] = user
            status = 'создан' if created else 'уже существует'
            self.stdout.write(f'  Пользователь {user.email} — {status}')

        # ========== Назначение ролей ==========
        user_roles = [
            ('admin@example.com', 'admin'),
            ('manager@example.com', 'manager'),
            ('user@example.com', 'user'),
            ('analyst@example.com', 'analyst'),
        ]
        for email, role_code in user_roles:
            ur, created = UserRole.objects.get_or_create(
                user=users[email], role=roles[role_code]
            )
            status = 'назначена' if created else 'уже назначена'
            self.stdout.write(f'  {email} → {role_code} — {status}')

        # ========== Правила доступа ==========
        # Админ: все действия на все ресурсы
        for res_code in resources:
            for act_code in actions:
                Permission.objects.get_or_create(
                    role=roles['admin'],
                    resource=resources[res_code],
                    action=actions[act_code],
                    defaults={'is_allowed': True},
                )

        # Менеджер: CRUD на customers и orders, read на documents и reports
        for res_code in ['customers', 'orders']:
            for act_code in ['read', 'create', 'update']:
                Permission.objects.get_or_create(
                    role=roles['manager'],
                    resource=resources[res_code],
                    action=actions[act_code],
                    defaults={'is_allowed': True},
                )

        for res_code in ['documents', 'reports']:
            Permission.objects.get_or_create(
                role=roles['manager'],
                resource=resources[res_code],
                action=actions['read'],
                defaults={'is_allowed': True},
            )

        # Пользователь: read на customers и orders
        for res_code in ['customers', 'orders']:
            Permission.objects.get_or_create(
                role=roles['user'],
                resource=resources[res_code],
                action=actions['read'],
                defaults={'is_allowed': True},
            )

        # Аналитик: read на все ресурсы
        for res_code in resources:
            Permission.objects.get_or_create(
                role=roles['analyst'],
                resource=resources[res_code],
                action=actions['read'],
                defaults={'is_allowed': True},
            )

        perm_count = Permission.objects.count()
        self.stdout.write(f'\n  Всего правил доступа: {perm_count}')

        self.stdout.write(self.style.SUCCESS('\n✅ Тестовые данные успешно созданы!'))
        self.stdout.write('\nТестовые аккаунты:')
        self.stdout.write('  admin@example.com    / admin123    (роль: admin)')
        self.stdout.write('  manager@example.com  / manager123  (роль: manager)')
        self.stdout.write('  user@example.com     / user123     (роль: user)')
        self.stdout.write('  analyst@example.com  / analyst123  (роль: analyst)')
