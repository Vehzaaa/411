from django.contrib import admin
from .models import (
    Ministry,
    ServiceItem,
    PostOfficeBranch,
    CitizenProfile,
    PaymentObligation,
    PaymentTransaction,
    OfficialReceipt,
    ERSReconciliationBatch,
    SystemAuditLog,
)


@admin.register(Ministry)
class MinistryAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'department', 'is_active')
    search_fields = ('code', 'name', 'department')
    list_filter = ('is_active',)


@admin.register(ServiceItem)
class ServiceItemAdmin(admin.ModelAdmin):
    list_display = ('service_code', 'name', 'ministry', 'category', 'fee_amount', 'ers_item_code', 'is_active')
    search_fields = ('service_code', 'name', 'ers_item_code')
    list_filter = ('ministry', 'category', 'is_active')


@admin.register(PostOfficeBranch)
class PostOfficeBranchAdmin(admin.ModelAdmin):
    list_display = ('branch_code', 'name', 'region', 'rollout_phase', 'is_operational')
    search_fields = ('branch_code', 'name', 'physical_location')
    list_filter = ('region', 'is_operational')


@admin.register(CitizenProfile)
class CitizenProfileAdmin(admin.ModelAdmin):
    list_display = ('identifier_number', 'full_name', 'identification_type', 'cellphone', 'created_at')
    search_fields = ('identifier_number', 'full_name', 'cellphone')
    list_filter = ('identification_type',)


@admin.register(PaymentObligation)
class PaymentObligationAdmin(admin.ModelAdmin):
    list_display = ('prn', 'service', 'payer', 'amount_due', 'status', 'created_at')
    search_fields = ('prn', 'payer__identifier_number', 'payer__full_name')
    list_filter = ('status', 'service__ministry')


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ('transaction_reference', 'obligation', 'branch', 'payment_method', 'amount_accepted', 'status', 'reconciled_with_ers', 'payment_timestamp')
    search_fields = ('transaction_reference', 'obligation__prn', 'teller_name')
    list_filter = ('status', 'payment_method', 'reconciled_with_ers', 'branch__region')


@admin.register(OfficialReceipt)
class OfficialReceiptAdmin(admin.ModelAdmin):
    list_display = ('receipt_number', 'transaction', 'ministry_ack_status', 'issued_at')
    search_fields = ('receipt_number', 'qr_verification_token', 'transaction__transaction_reference')
    list_filter = ('ministry_ack_status',)


@admin.register(ERSReconciliationBatch)
class ERSReconciliationBatchAdmin(admin.ModelAdmin):
    list_display = ('batch_number', 'created_by_officer', 'total_transactions', 'total_amount_collected', 'status', 'govt_general_account_ref', 'created_at')
    search_fields = ('batch_number', 'govt_general_account_ref')
    list_filter = ('status',)


@admin.register(SystemAuditLog)
class SystemAuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'actor', 'role', 'action')
    search_fields = ('actor', 'action', 'details')
    list_filter = ('role',)
