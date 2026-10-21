from django import forms
from .models import (
    Ministry,
    ServiceItem,
    PostOfficeBranch,
    CitizenProfile,
    PaymentObligation,
    PaymentTransaction,
)


class ServiceRequestForm(forms.Form):
    branch = forms.ModelChoiceField(
        queryset=PostOfficeBranch.objects.filter(is_operational=True),
        empty_label="-- Select EPTC Post Office Collection Hub --",
        widget=forms.Select(attrs={'class': 'form-control select-hub', 'id': 'id_branch'})
    )
    service = forms.ModelChoiceField(
        queryset=ServiceItem.objects.filter(is_active=True).select_related('ministry'),
        empty_label="-- Select Government Service & Fee --",
        widget=forms.Select(attrs={'class': 'form-control select-service', 'id': 'id_service'})
    )
    id_type = forms.ChoiceField(
        choices=CitizenProfile.ID_TYPE_CHOICES,
        initial='NATIONAL_ID',
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'id_type'})
    )
    identifier_number = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g. 9901015100011 or TIN-882901',
            'id': 'id_identifier_number'
        })
    )
    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Full Name or Registered Business Name',
            'id': 'id_full_name'
        })
    )
    cellphone = forms.CharField(
        max_length=30,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+268 7612 3456',
            'id': 'id_cellphone'
        })
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Optional application details or documents inspected'
        })
    )


class CollectPaymentForm(forms.Form):
    payment_method = forms.ChoiceField(
        choices=PaymentTransaction.PAYMENT_METHOD_CHOICES,
        initial='CASH',
        widget=forms.Select(attrs={'class': 'form-control select-method', 'id': 'id_payment_method'})
    )
    amount_tendered = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control font-weight-bold',
            'placeholder': '0.00',
            'step': '0.50',
            'id': 'id_amount_tendered'
        })
    )
    payer_payment_token = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g. MoMo / e-Mali Phone # or Card Auth Code',
            'id': 'id_payer_payment_token'
        })
    )
    teller_name = forms.CharField(
        max_length=100,
        initial="N. Dlamini (EPTC Staff)",
        widget=forms.TextInput(attrs={'class': 'form-control', 'id': 'id_teller_name'})
    )


class CitizenInquiryForm(forms.Form):
    search_query = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter Receipt # (e.g. EPTC-REC-2026-...) or PRN or National ID...',
            'id': 'id_search_query'
        })
    )


class ERSReconciliationForm(forms.Form):
    officer_name = forms.CharField(
        max_length=100,
        initial="ERS Revenue Officer S. Mabuza",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    reconciliation_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Audit reconciliation notes for Treasury transfer...'
        })
    )
