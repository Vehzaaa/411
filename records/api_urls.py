from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import (
    AuthContextView,
    ServiceCatalogViewSet,
    PaymentProcessingView,
    PaymentReferenceView,
    ReceiptLookupView,
    TransactionViewSet,
    ReportsView,
    AdminAdministrationView,
)

router = DefaultRouter()
router.register(r'services', ServiceCatalogViewSet, basename='api-service')
router.register(r'transactions', TransactionViewSet, basename='api-transaction')

urlpatterns = [
    path('auth/', AuthContextView.as_view(), name='api-auth'),
    path('payments/process/', PaymentProcessingView.as_view(), name='api-payment-process'),
    path('payments/verify-prn/', PaymentReferenceView.as_view(), name='api-payment-verify-prn'),
    path('payments/receipt/', ReceiptLookupView.as_view(), name='api-payment-receipt'),
    path('reports/', ReportsView.as_view(), name='api-reports'),
    path('admin/', AdminAdministrationView.as_view(), name='api-admin'),
    path('', include(router.urls)),
]
