from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('counter/', views.post_office_counter, name='post_office_counter'),
    path('receipts/<int:pk>/', views.receipt_detail, name='receipt_detail'),
    path('citizen/', views.citizen_portal, name='citizen_portal'),
    path('ers-admin/', views.ers_admin_portal, name='ers_admin_portal'),
    path('ministry-gateway/', views.ministry_gateway, name='ministry_gateway'),
    path('architecture-dfd/', views.dfd_visualizer, name='dfd_level2'),
    path('api-sandbox/', views.api_sandbox, name='api_sandbox'),
    path('export/transactions/', views.export_transactions_csv, name='export_transactions_csv'),
]
