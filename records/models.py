from django.db import models
from django.utils import timezone
import uuid


class Ministry(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    department = models.CharField(max_length=120, blank=True)
    contact_email = models.EmailField(blank=True)
    system_endpoint = models.CharField(max_length=200, default="https://giyh.gov.sz/api/notifications/")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Ministries"
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class ServiceItem(models.Model):
    CATEGORY_CHOICES = [
        ('CIVIL_REG', 'Civil Registration & Vital Statistics'),
        ('TRAVEL_DOCS', 'Passports & Travel Documents'),
        ('BUSINESS_LIC', 'Company Registration & Commercial Licences'),
        ('TRANSPORT', 'Driver Licences & Vehicle Services'),
        ('PERMITS', 'Immigration, Visas & Residence Permits'),
        ('OTHER', 'General Government Services'),
    ]

    ministry = models.ForeignKey(Ministry, on_delete=models.CASCADE, related_name='services')
    service_code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=150)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default='CIVIL_REG')
    fee_amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=5, default="SZL")
    ers_item_code = models.CharField(max_length=40)
    requirements_summary = models.TextField()
    processing_time_days = models.PositiveIntegerField(default=5)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['ministry', 'name']

    def __str__(self):
        return f"{self.name} - E{self.fee_amount} ({self.service_code})"

    @property
    def formatted_fee(self):
        return f"E {self.fee_amount:,.2f}"


class PostOfficeBranch(models.Model):
    REGION_CHOICES = [
        ('HHOHHO', 'Hhohho Region'),
        ('MANZINI', 'Manzini Region'),
        ('LUBOMBO', 'Lubombo Region'),
        ('SHISELWENI', 'Shiselweni Region'),
    ]

    branch_code = models.CharField(max_length=25, unique=True)
    name = models.CharField(max_length=120)
    region = models.CharField(max_length=20, choices=REGION_CHOICES)
    physical_location = models.CharField(max_length=200)
    contact_phone = models.CharField(max_length=30, default="+268 2405 2000")
    teller_workstations = models.PositiveIntegerField(default=3)
    is_operational = models.BooleanField(default=True)
    rollout_phase = models.CharField(max_length=40, default="Phase II (16 EPTC Hubs)")

    class Meta:
        verbose_name_plural = "Post Office Branches"
        ordering = ['region', 'name']

    def __str__(self):
        return f"{self.name} [{self.get_region_display()}]"


class CitizenProfile(models.Model):
    ID_TYPE_CHOICES = [
        ('NATIONAL_ID', 'Eswatini National Identity (PIN)'),
        ('PASSPORT', 'Foreign Travel Passport'),
        ('COMPANY_TIN', 'Company Tax Identification / Reg Number'),
    ]

    identification_type = models.CharField(max_length=20, choices=ID_TYPE_CHOICES, default='NATIONAL_ID')
    identifier_number = models.CharField(max_length=50, db_index=True)
    full_name = models.CharField(max_length=150)
    cellphone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    residential_address = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.full_name} ({self.identifier_number})"


class PaymentObligation(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending Payment at Post Office'),
        ('PAID', 'Payment Collected & Validated'),
        ('CANCELLED', 'Request Cancelled'),
        ('FULFILLED', 'Service Delivered / Document Issued'),
    ]

    prn = models.CharField(max_length=40, unique=True, db_index=True)
    service = models.ForeignKey(ServiceItem, on_delete=models.CASCADE, related_name='obligations')
    payer = models.ForeignKey(CitizenProfile, on_delete=models.CASCADE, related_name='obligations')
    originating_branch = models.ForeignKey(PostOfficeBranch, on_delete=models.SET_NULL, null=True, blank=True)
    amount_due = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.prn} - {self.service.name}"

    @staticmethod
    def generate_prn():
        return f"PRN-{timezone.now().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"

    def save(self, *args, **kwargs):
        if not self.prn:
            self.prn = PaymentObligation.generate_prn()
        if not self.amount_due and self.service:
            self.amount_due = self.service.fee_amount
        super().save(*args, **kwargs)


class PaymentTransaction(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('CASH', 'Cash Over-the-Counter'),
        ('MOMO', 'MTN Mobile Money (MoMo)'),
        ('EMALI', 'Eswatini Mobile e-Mali'),
        ('CARD', 'Debit / Credit Card (Point of Sale)'),
    ]

    TRANSACTION_STATUS_CHOICES = [
        ('ACCEPTED', 'Accepted & Validated'),
        ('FLAGGED', 'Obligation Mismatch / Underpayment Flagged'),
        ('FAILED', 'Transaction Aborted / Failed'),
    ]

    transaction_reference = models.CharField(max_length=50, unique=True, db_index=True)
    obligation = models.OneToOneField(PaymentObligation, on_delete=models.CASCADE, related_name='payment')
    branch = models.ForeignKey(PostOfficeBranch, on_delete=models.CASCADE, related_name='transactions')
    teller_username = models.CharField(max_length=80, default="eptc.teller")
    teller_name = models.CharField(max_length=120, default="EPTC Counter Officer")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='CASH')
    payer_payment_token = models.CharField(max_length=80, blank=True)
    amount_tendered = models.DecimalField(max_digits=10, decimal_places=2)
    amount_accepted = models.DecimalField(max_digits=10, decimal_places=2)
    change_returned = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    status = models.CharField(max_length=20, choices=TRANSACTION_STATUS_CHOICES, default='ACCEPTED')
    validation_notes = models.TextField(blank=True)
    payment_timestamp = models.DateTimeField(auto_now_add=True)
    reconciled_with_ers = models.BooleanField(default=False)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    reconciliation_batch = models.ForeignKey(
        'ERSReconciliationBatch',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='transactions'
    )

    class Meta:
        ordering = ['-payment_timestamp']

    def __str__(self):
        return f"{self.transaction_reference} - {self.branch.name}"

    @staticmethod
    def generate_reference():
        return f"TXN-EPTC-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    def check_obligation_match(self):
        required = self.obligation.amount_due
        if self.amount_tendered < required:
            return False, f"Underpayment: Tendered E{self.amount_tendered} is less than required obligation E{required}."
        if self.payment_method != 'CASH' and self.amount_tendered != required:
            return False, f"Electronic payment must match the required obligation E{required}."
        return True, "Payment amount satisfies statutory obligation."


class OfficialReceipt(models.Model):
    receipt_number = models.CharField(max_length=50, unique=True, db_index=True)
    transaction = models.OneToOneField(PaymentTransaction, on_delete=models.CASCADE, related_name='receipt')
    qr_verification_token = models.CharField(max_length=100, unique=True)
    ministry_notification_sent = models.BooleanField(default=True)
    ministry_ack_status = models.CharField(
        max_length=30,
        choices=[
            ('DELIVERED', 'Delivered to Ministry Gateway'),
            ('ACKNOWLEDGED', 'Acknowledged by Ministry'),
            ('SERVICE_ISSUED', 'Service Document Issued / Completed'),
        ],
        default='DELIVERED'
    )
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-issued_at']

    def __str__(self):
        return f"{self.receipt_number} ({self.transaction.transaction_reference})"

    @staticmethod
    def generate_receipt_number():
        return f"EPTC-REC-{timezone.now().strftime('%Y')}-{uuid.uuid4().hex[:8].upper()}"


class ERSReconciliationBatch(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending ERS Review'),
        ('RECONCILED', 'Reconciled & Balanced'),
        ('CREDITED_TO_GENERAL_ACCOUNT', 'Credited to Government General Account'),
    ]

    batch_number = models.CharField(max_length=50, unique=True)
    created_by_officer = models.CharField(max_length=120, default="ERS Revenue Compliance Desk")
    total_transactions = models.PositiveIntegerField(default=0)
    total_amount_collected = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    status = models.CharField(max_length=35, choices=STATUS_CHOICES, default='PENDING')
    govt_general_account_ref = models.CharField(max_length=80, blank=True)
    reconciliation_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    settled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "ERS Reconciliation Batches"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.batch_number} - E{self.total_amount_collected:,.2f}"


class SystemAuditLog(models.Model):
    actor = models.CharField(max_length=100)
    role = models.CharField(max_length=60)
    action = models.CharField(max_length=150)
    ip_address = models.CharField(max_length=45, default="127.0.0.1")
    timestamp = models.DateTimeField(auto_now_add=True)
    details = models.TextField(blank=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"[{self.timestamp.strftime('%Y-%m-%d %H:%M')}] {self.role}: {self.action}"
