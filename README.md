# Backend: Система аутентификации и авторизации

Собственная система аутентификации и авторизации пользователей на Django REST Framework.

## Стек

- **Python 3.10+**
- **Django 4.2** + **Django REST Framework 3.14**
- **PostgreSQL 16** (через Docker)
- Собственная токен-аутентификация
- Собственная RBAC-авторизация

## Структура проекта

```
Testovoe/
├── config/                  # Настройки Django-проекта
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── accounts/                # Модуль пользователей
│   ├── models.py            # User, AuthToken
│   ├── managers.py          # UserManager
│   ├── authentication.py    # CustomTokenAuthentication
│   ├── serializers.py       # Register, Login, Profile
│   ├── views.py             # Register, Login, Logout, Profile
│   ├── auth_urls.py         # /api/auth/...
│   └── user_urls.py         # /api/users/...
├── authorization/           # Модуль авторизации (RBAC)
│   ├── models.py            # Role, UserRole, Resource, Action, Permission
│   ├── permissions.py       # RBACPermission, IsAdminRole
│   ├── serializers.py       # CRUD-сериализаторы
│   ├── views.py             # Admin ViewSets
│   ├── urls.py              # /api/admin/...
│   └── management/commands/
│       └── seed_data.py     # Тестовые данные
├── mock_resources/          # Mock бизнес-ресурсы
│   ├── views.py             # Customers, Orders, Documents, Reports
│   └── urls.py              # /api/mock/...
├── manage.py
├── requirements.txt
└── README.md
```

## Структура БД

### Таблица `users`
| Поле | Тип | Описание |
|------|-----|----------|
| id | BigAutoField | PK |
| email | EmailField | Уникальный email (логин) |
| first_name | CharField | Имя |
| last_name | CharField | Фамилия |
| middle_name | CharField | Отчество |
| password | CharField | Хеш пароля (PBKDF2) |
| is_active | BooleanField | Активен (soft delete) |
| is_staff | BooleanField | Сотрудник |
| created_at | DateTimeField | Дата создания |
| updated_at | DateTimeField | Дата обновления |

### Таблица `auth_tokens`
| Поле | Тип | Описание |
|------|-----|----------|
| id | BigAutoField | PK |
| key | CharField(64) | Уникальный токен |
| user_id | FK → users | Владелец токена |
| created_at | DateTimeField | Дата создания |
| expires_at | DateTimeField | Дата истечения |

### Таблица `roles`
| Поле | Тип | Описание |
|------|-----|----------|
| id | BigAutoField | PK |
| name | CharField | Название роли |
| code | CharField | Уникальный код |
| description | TextField | Описание |

### Таблица `user_roles`
| Поле | Тип | Описание |
|------|-----|----------|
| id | BigAutoField | PK |
| user_id | FK → users | Пользователь |
| role_id | FK → roles | Роль |

### Таблица `resources`
| Поле | Тип | Описание |
|------|-----|----------|
| id | BigAutoField | PK |
| name | CharField | Название ресурса |
| code | CharField | Уникальный код |
| description | TextField | Описание |

### Таблица `actions`
| Поле | Тип | Описание |
|------|-----|----------|
| id | BigAutoField | PK |
| name | CharField | Название действия |
| code | CharField | Уникальный код |

### Таблица `permissions`
| Поле | Тип | Описание |
|------|-----|----------|
| id | BigAutoField | PK |
| role_id | FK → roles | Роль |
| resource_id | FK → resources | Ресурс |
| action_id | FK → actions | Действие |
| is_allowed | BooleanField | Разрешено/Запрещено |
| created_at | DateTimeField | Дата создания |
| updated_at | DateTimeField | Дата обновления |

### Связи
- **users ↔ roles** — many-to-many через `user_roles`
- **permissions** связывает роль, ресурс и действие (unique constraint)

## Схема разграничения прав (RBAC)

### Концепция

Система реализует **Role-Based Access Control (RBAC)**:

```
Пользователь → Роль(и) → Правило доступа (Permission) → Ресурс + Действие
```

### Участники модели доступа

1. **Пользователь (User)** — субъект, выполняющий запросы
2. **Роль (Role)** — набор полномочий (admin, manager, user, analyst)
3. **Ресурс (Resource)** — объект, к которому запрашивается доступ (customers, orders, documents, reports)
4. **Действие (Action)** — тип операции (read, create, update, delete)
5. **Правило доступа (Permission)** — связка «роль + ресурс + действие + is_allowed»

### Как пользователь получает права

1. Администратор назначает пользователю одну или несколько ролей
2. Каждая роль имеет набор разрешений (Permission)
3. Разрешение определяет, может ли роль выполнить конкретное действие над конкретным ресурсом

### Как проверяется доступ

При каждом запросе к защищённому ресурсу:

1. **Аутентификация**: из заголовка `Authorization: Token <key>` извлекается токен → определяется пользователь
2. **Определение ресурса**: каждый View имеет атрибут `resource_code` (например, `'customers'`)
3. **Определение действия**: HTTP-метод маппится на действие:
   - `GET` → `read`
   - `POST` → `create`
   - `PATCH/PUT` → `update`
   - `DELETE` → `delete`
4. **Проверка прав**: система ищет Permission, где:
   - `role` ∈ роли пользователя
   - `resource.code` = код ресурса
   - `action.code` = код действия
   - `is_allowed = True`
5. **Результат**:
   - Нет токена / невалидный → `401 Unauthorized`
   - Нет подходящего Permission → `403 Forbidden`
   - Permission найден → `200 OK` (данные возвращаются)

## API-эндпоинты

### Аутентификация
| Метод | URL | Описание | Доступ |
|-------|-----|----------|--------|
| POST | `/api/auth/register/` | Регистрация | Открытый |
| POST | `/api/auth/login/` | Вход (получение токена) | Открытый |
| POST | `/api/auth/logout/` | Выход (инвалидация токена) | Авторизованный |

### Профиль пользователя
| Метод | URL | Описание | Доступ |
|-------|-----|----------|--------|
| GET | `/api/users/me/` | Получить профиль | Авторизованный |
| PATCH | `/api/users/me/` | Обновить профиль | Авторизованный |
| DELETE | `/api/users/me/` | Мягкое удаление аккаунта | Авторизованный |

### Администрирование (только admin)
| Метод | URL | Описание |
|-------|-----|----------|
| GET/POST | `/api/admin/roles/` | Список / Создание ролей |
| GET/PATCH/DELETE | `/api/admin/roles/{id}/` | Детали / Обновление / Удаление роли |
| GET/POST | `/api/admin/resources/` | Список / Создание ресурсов |
| GET/PATCH/DELETE | `/api/admin/resources/{id}/` | Детали / Обновление / Удаление ресурса |
| GET/POST | `/api/admin/actions/` | Список / Создание действий |
| GET/PATCH/DELETE | `/api/admin/actions/{id}/` | Детали / Обновление / Удаление действия |
| GET/POST | `/api/admin/permissions/` | Список / Создание правил доступа |
| GET/PATCH/DELETE | `/api/admin/permissions/{id}/` | Детали / Обновление / Удаление правила |
| POST | `/api/admin/users/{id}/assign-role/` | Назначить роль пользователю |
| POST | `/api/admin/roles/{id}/assign-permission/` | Назначить разрешение роли |

### Mock бизнес-ресурсы
| Метод | URL | Описание |
|-------|-----|----------|
| GET | `/api/mock/customers/` | Список клиентов |
| GET | `/api/mock/orders/` | Список заказов |
| GET | `/api/mock/documents/` | Список документов |
| GET | `/api/mock/reports/` | Список отчётов |

## Запуск проекта

### 1. Запуск PostgreSQL через Docker

```bash
cd c:\Users\ALM1\Documents\BEKA\Testovoe
docker-compose up -d
```

PostgreSQL будет доступен на `localhost:5432` (БД: `auth_system`, user/pass: `postgres/postgres`).

### 2. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 3. Миграции

```bash
python manage.py makemigrations accounts authorization
python manage.py migrate
```

### 4. Загрузка тестовых данных

```bash
python manage.py seed_data
```

### 5. Запуск сервера

```bash
python manage.py runserver
```

Сервер запустится на `http://127.0.0.1:8000/`

## Тестовые данные

### Пользователи

| Email | Пароль | Роль | Права |
|-------|--------|------|-------|
| admin@example.com | admin123 | admin | Все действия на все ресурсы |
| manager@example.com | manager123 | manager | CRUD клиенты/заказы, чтение документов/отчётов |
| user@example.com | user123 | user | Чтение клиентов и заказов |
| analyst@example.com | analyst123 | analyst | Чтение всех ресурсов |

### Матрица доступа

| Роль | customers | orders | documents | reports |
|------|-----------|--------|-----------|---------|
| admin | CRUD | CRUD | CRUD | CRUD |
| manager | CRU | CRU | R | R |
| user | R | R | — | — |
| analyst | R | R | R | R |

*C = create, R = read, U = update, D = delete*

## Проверка работы

### Логин (получение токена)

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/ ^
  -H "Content-Type: application/json" ^
  -d "{\"email\":\"admin@example.com\",\"password\":\"admin123\"}"
```

### Запрос с токеном (200 OK)

```bash
curl http://127.0.0.1:8000/api/mock/customers/ ^
  -H "Authorization: Token <ваш_токен>"
```

### Запрос без токена (401)

```bash
curl http://127.0.0.1:8000/api/mock/customers/
```

### Запрос без прав (403)

```bash
# Залогиньтесь как user@example.com, затем попробуйте POST
curl -X POST http://127.0.0.1:8000/api/mock/customers/ ^
  -H "Authorization: Token <токен_user>" ^
  -H "Content-Type: application/json"
```
