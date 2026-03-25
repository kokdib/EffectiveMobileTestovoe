from django.urls import path
from .views import CustomersView, OrdersView, DocumentsView, ReportsView

urlpatterns = [
    path('customers/', CustomersView.as_view(), name='mock-customers'),
    path('orders/', OrdersView.as_view(), name='mock-orders'),
    path('documents/', DocumentsView.as_view(), name='mock-documents'),
    path('reports/', ReportsView.as_view(), name='mock-reports'),
]
