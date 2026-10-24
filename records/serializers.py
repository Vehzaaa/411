from rest_framework import serializers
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


class MinistrySerializer(serializers.ModelSerializer):
    services_count = serializers.IntegerField(source='services.count', read_only=True)

    class Meta:
        model = Ministry
        fields = [
            'id', 'code', 'name', 'department',
            'contact_email', 'system_endpoint', 'is_active',
            'services_count'
        ]


class ServiceItemSerializer(serializers.ModelSerializer):
    ministry_name = serializers.CharField(source='ministry.name', read_only=True)
    ministry_code = serializers.CharField(source='ministry.code', read_only=True)
    formatted_fee = serializers.ReadOnlyField()

    class Meta:
        model = ServiceItem
        fields = [
            'id', 'ministry', 'ministry_code', 'ministry_name',
            'service_code', 'name', 'category', 'fee_amount',
            'currency', 'formatted_fee', 'ers_item_code',
            'requirements_summary', 'processing_time_days', 'is_active'
        ]


class PostOfficeBranchSerializer(serializers.ModelSerializer):
    region_display = serializers.CharField(source='get_region_display', read_only=True)

    class Meta:
        model = PostOfficeBranch
        fields = [
            'id', 'branch_code', 'name', 'region',
            'region_display', 'physical_location', 'contact_phone',
            'teller_workstations', 'is_operational', 'rollout_phase'
        ]


class CitizenProfileSerializer(serializers.ModelSerializer):
    id_type_display = serializers.CharField(source='get_identification_type_display', read_only=True)

    class Meta:
        model = CitizenProfile
        fields = [
            'id', 'identification_type', 'id_type_display',
            'identifier_number', 'full_name', 'cellphone',
            'email', 'residential_address', 'created_at'
        ]


class PaymentObligationSerializer(serializers.ModelSerializer):
    service_name = serializers.CharField(source='service.name', read_only=True)
    ministry_name = serializers.CharField(source='service.ministry.name', read_only=True)
    payer_name = serializers.CharField(source='payer.full_name', read_only=True)
    payer_identifier = serializers.CharField(source='payer.identifier_number', read_only=True)
    branch_name = serializers.CharField(source='originating_branch.name', read_only=True, default='')

    class Meta:
        model = PaymentObligation
        fields = [
            'id', 'prn', 'service', 'service_name', 'ministry_name',
            'payer', 'payer_name', 'payer_identifier',
            'originating_branch', 'branch_name',
            'amount_due', 'status', 'notes', 'created_at', 'updated_at'
        ]


class OfficialReceiptSerializer(serializers.ModelSerializer):
    prn = serializers.CharField(source='transaction.obligation.prn', read_only=True)
    service_name = serializers.CharField(source='transaction.obligation.service.name', read_only=True)
    ministry_name = serializers.CharField(source='transaction.obligation.service.ministry.name', read_only=True)
    payer_name = serializers.CharField(source='transaction.obligation.payer.full_name', read_only=True)
    payer_id = serializers.CharField(source='transaction.obligation.payer.identifier_number', read_only=True)
    amount_paid = serializers.DecimalField(source='transaction.amount_accepted', max_digits=10, decimal_places=2, read_only=True)
    payment_method = serializers.CharField(source='transaction.get_payment_method_display', read_only=True)
    branch_name = serializers.CharField(source='transaction.branch.name', read_only=True)
    teller_name = serializers.CharField(source='transaction.teller_name', read_only=True)

    class Meta:
        model = OfficialReceipt
        fields = [
            'id', 'receipt_number', 'prn', 'service_name', 'ministry_name',
            'payer_name', 'payer_id', 'amount_paid', 'payment_method',
            'branch_name', 'teller_name', 'qr_verification_token',
            'ministry_notification_sent', 'ministry_ack_status',
            'issued_at'
        ]


class PaymentTransactionSerializer(serializers.ModelSerializer):
    prn = serializers.CharField(source='obligation.prn', read_only=True)
    service_name = serializers.CharField(source='obligation.service.name', read_only=True)
    ministry_code = serializers.CharField(source='obligation.service.ministry.code', read_only=True)
    payer_name = serializers.CharField(source='obligation.payer.full_name', read_only=True)
    branch_name = serializers.CharField(source='branch.name', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)
    receipt_details = OfficialReceiptSerializer(source='receipt', read_only=True)

    class Meta:
        model = PaymentTransaction
        fields = [
            'id', 'transaction_reference', 'prn', 'service_name',
            'ministry_code', 'payer_name', 'branch', 'branch_name',
            'teller_username', 'teller_name', 'payment_method',
            'payment_method_display', 'payer_payment_token',
            'amount_tendered', 'amount_accepted', 'change_returned',
            'status', 'validation_notes', 'payment_timestamp',
            'reconciled_with_ers', 'reconciled_at', 'reconciliation_batch',
            'receipt_details'
        ]


class ProcessPaymentInputSerializer(serializers.Serializer):
    prn = serializers.CharField(required=False, allow_blank=True)
    service_id = serializers.IntegerField(required=False)
    branch_id = serializers.IntegerField(required=True)
    payer_name = serializers.CharField(required=False)
    payer_id_type = serializers.ChoiceField(choices=CitizenProfile.ID_TYPE_CHOICES, required=False, default='NATIONAL_ID')
    payer_id_number = serializers.CharField(required=False)
    payer_phone = serializers.CharField(required=False)
    payment_method = serializers.ChoiceField(choices=['CASH', 'MOMO', 'EMALI', 'CARD'], default='CASH')
    payer_payment_token = serializers.CharField(required=False, allow_blank=True)
    amount_tendered = serializers.DecimalField(max_digits=10, decimal_places=2)
    teller_username = serializers.CharField(required=False, default='eptc.teller', max_length=80)
    teller_name = serializers.CharField(required=False, default='EPTC Teller', max_length=120)

    def validate(self, attributes):
        if not attributes.get('prn') and not attributes.get('service_id'):
            raise serializers.ValidationError("Provide either 'prn' or 'service_id'.")

        if not attributes.get('prn'):
            required = ('payer_name', 'payer_id_number', 'payer_phone')
            missing = [field for field in required if not attributes.get(field)]
            if missing:
                raise serializers.ValidationError({field: 'This field is required for a new request.' for field in missing})
        return attributes


class ERSReconciliationBatchSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ERSReconciliationBatch
        fields = [
            'id', 'batch_number', 'created_by_officer',
            'total_transactions', 'total_amount_collected',
            'status', 'status_display', 'govt_general_account_ref',
            'reconciliation_notes', 'created_at', 'settled_at'
        ]


class SystemAuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemAuditLog
        fields = '__all__'
