from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from authorization.permissions import RBACPermission


class CustomersView(APIView):
    """
    GET /api/mock/customers/ — Список клиентов (mock).
    Требует прав: resource=customers, action=read.
    """
    permission_classes = [IsAuthenticated, RBACPermission]
    resource_code = 'customers'

    def get(self, request):
        data = [
            {'id': 1, 'name': 'ООО «Альфа»', 'email': 'alpha@example.com', 'phone': '+7 (700) 111-11-11'},
            {'id': 2, 'name': 'ИП Иванов И.И.', 'email': 'ivanov@example.com', 'phone': '+7 (700) 222-22-22'},
            {'id': 3, 'name': 'ТОО «Бета»', 'email': 'beta@example.com', 'phone': '+7 (700) 333-33-33'},
            {'id': 4, 'name': 'АО «Гамма»', 'email': 'gamma@example.com', 'phone': '+7 (700) 444-44-44'},
        ]
        return Response({'count': len(data), 'results': data})

    def post(self, request):
        return Response({'message': 'Клиент создан (mock).', 'data': request.data}, status=201)


class OrdersView(APIView):
    """
    GET /api/mock/orders/ — Список заказов (mock).
    Требует прав: resource=orders, action=read.
    """
    permission_classes = [IsAuthenticated, RBACPermission]
    resource_code = 'orders'

    def get(self, request):
        data = [
            {'id': 1, 'number': 'ORD-001', 'customer': 'ООО «Альфа»', 'total': 150000, 'status': 'Выполнен'},
            {'id': 2, 'number': 'ORD-002', 'customer': 'ИП Иванов И.И.', 'total': 85000, 'status': 'В обработке'},
            {'id': 3, 'number': 'ORD-003', 'customer': 'ТОО «Бета»', 'total': 220000, 'status': 'Доставлен'},
        ]
        return Response({'count': len(data), 'results': data})

    def post(self, request):
        return Response({'message': 'Заказ создан (mock).', 'data': request.data}, status=201)


class DocumentsView(APIView):
    """
    GET /api/mock/documents/ — Список документов (mock).
    Требует прав: resource=documents, action=read.
    """
    permission_classes = [IsAuthenticated, RBACPermission]
    resource_code = 'documents'

    def get(self, request):
        data = [
            {'id': 1, 'title': 'Договор №1', 'type': 'contract', 'date': '2026-01-15'},
            {'id': 2, 'title': 'Счёт-фактура №42', 'type': 'invoice', 'date': '2026-02-20'},
            {'id': 3, 'title': 'Акт выполненных работ', 'type': 'act', 'date': '2026-03-01'},
        ]
        return Response({'count': len(data), 'results': data})

    def post(self, request):
        return Response({'message': 'Документ создан (mock).', 'data': request.data}, status=201)


class ReportsView(APIView):
    """
    GET /api/mock/reports/ — Список отчётов (mock).
    Требует прав: resource=reports, action=read.
    """
    permission_classes = [IsAuthenticated, RBACPermission]
    resource_code = 'reports'

    def get(self, request):
        data = [
            {'id': 1, 'title': 'Отчёт по продажам за январь', 'type': 'sales', 'period': '2026-01'},
            {'id': 2, 'title': 'Финансовый отчёт Q1', 'type': 'finance', 'period': '2026-Q1'},
            {'id': 3, 'title': 'Отчёт по клиентам', 'type': 'customers', 'period': '2026-03'},
        ]
        return Response({'count': len(data), 'results': data})

    def post(self, request):
        return Response({'message': 'Отчёт создан (mock).', 'data': request.data}, status=201)
