from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.db.models import Sum, Count, Q
from django.utils import timezone
from decimal import Decimal
import uuid
import csv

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
from .workflow import Tender, WorkflowError, capture_request, collect_payment, reconcile, update_ministry_status
from .forms import (
    ServiceRequestForm,
    CollectPaymentForm,
    CitizenInquiryForm,
    ERSReconciliationForm,
)


def dashboard(request):
    total_revenue = PaymentTransaction.objects.filter(status='ACCEPTED').aggregate(
        total=Sum('amount_accepted')
    )['total'] or Decimal('0.00')

    total_transactions = PaymentTransaction.objects.filter(status='ACCEPTED').count()

    reconciled_sum = PaymentTransaction.objects.filter(
        status='ACCEPTED', reconciled_with_ers=True
    ).aggregate(total=Sum('amount_accepted'))['total'] or Decimal('0.00')

    unreconciled_sum = PaymentTransaction.objects.filter(
        status='ACCEPTED', reconciled_with_ers=False
    ).aggregate(total=Sum('amount_accepted'))['total'] or Decimal('0.00')

    unreconciled_count = PaymentTransaction.objects.filter(
        status='ACCEPTED', reconciled_with_ers=False
    ).count()

    recent_transactions = PaymentTransaction.objects.select_related(
        'obligation', 'obligation__service', 'obligation__service__ministry',
        'obligation__payer', 'branch', 'receipt'
    ).order_by('-payment_timestamp')[:8]

    ministry_breakdown = PaymentTransaction.objects.filter(status='ACCEPTED').values(
        'obligation__service__ministry__name', 'obligation__service__ministry__code'
    ).annotate(
        total=Sum('amount_accepted'),
        count=Count('id')
    ).order_by('-total')

    regional_breakdown = PaymentTransaction.objects.filter(status='ACCEPTED').values(
        'branch__region'
    ).annotate(
        total=Sum('amount_accepted'),
        count=Count('id')
    ).order_by('-total')

    context = {
        'total_revenue': total_revenue,
        'total_transactions': total_transactions,
        'reconciled_sum': reconciled_sum,
        'unreconciled_sum': unreconciled_sum,
        'unreconciled_count': unreconciled_count,
        'recent_transactions': recent_transactions,
        'ministry_breakdown': ministry_breakdown,
        'regional_breakdown': regional_breakdown,
        'branches_count': PostOfficeBranch.objects.filter(is_operational=True).count(),
        'services_count': ServiceItem.objects.filter(is_active=True).count(),
        'ministries_count': Ministry.objects.filter(is_active=True).count(),
    }
    return render(request, 'records/dashboard.html', context)


def post_office_counter(request):
    if request.method == 'POST' and request.POST.get('action') == 'process_payment':
        try:
            payment, receipt = collect_payment(Tender(
                branch_id=int(request.POST.get('branch_id') or 0),
                service_id=int(request.POST.get('service_id') or 0) or None,
                prn=request.POST.get('prn', ''),
                amount=Decimal(request.POST.get('amount_tendered', '0')),
                method=request.POST.get('payment_method', 'CASH'),
                teller_name=request.POST.get('teller_name', ''),
                teller_username=request.user.username if request.user.is_authenticated else 'eptc.teller',
                token=request.POST.get('payer_payment_token', ''),
                payer_name=request.POST.get('full_name', ''),
                payer_id_type=request.POST.get('id_type', 'NATIONAL_ID'),
                payer_id_number=request.POST.get('identifier_number', ''),
                payer_phone=request.POST.get('cellphone', ''),
            ))
        except (WorkflowError, ValueError, ArithmeticError) as exc:
            messages.error(request, str(exc))
            return redirect('post_office_counter')
        messages.success(request, f'Receipt {receipt.receipt_number} issued. Change: E{payment.change_returned:,.2f}.')
        return redirect('receipt_detail', pk=receipt.pk)

    return render(request, 'records/post_office_counter.html', {
        'branches': PostOfficeBranch.objects.filter(is_operational=True),
        'services': ServiceItem.objects.filter(is_active=True, ministry__is_active=True).select_related('ministry'),
    })

def receipt_detail(request, pk):
    receipt = get_object_or_404(
        OfficialReceipt.objects.select_related(
            'transaction',
            'transaction__obligation',
            'transaction__obligation__service',
            'transaction__obligation__service__ministry',
            'transaction__obligation__payer',
            'transaction__branch'
        ),
        pk=pk
    )
    return render(request, 'records/receipt_detail.html', {'receipt': receipt})


def citizen_portal(request):
    query = request.GET.get('q', '').strip()
    if request.method == 'POST' and request.POST.get('action') == 'generate_prn':
        try:
            obligation = capture_request(
                service_id=int(request.POST.get('service_id') or 0),
                payer_name=request.POST.get('full_name', ''),
                payer_id_type=request.POST.get('id_type', 'NATIONAL_ID'),
                payer_id_number=request.POST.get('id_number', ''),
                payer_phone=request.POST.get('phone', ''),
            )
        except (WorkflowError, ValueError) as exc:
            messages.error(request, str(exc))
            return redirect('citizen_portal')
        messages.success(request, f'Payment reference {obligation.prn} created. Pay E{obligation.amount_due:,.2f} at an EPTC Post Office.')
        return redirect(f'{request.path}?q={obligation.prn}')

    receipts = OfficialReceipt.objects.none()
    obligations = PaymentObligation.objects.none()
    if query:
        receipts = OfficialReceipt.objects.filter(
            Q(receipt_number__iexact=query) |
            Q(transaction__obligation__prn__iexact=query)
        ).select_related(
            'transaction__obligation__service__ministry',
            'transaction__obligation__payer', 'transaction__branch'
        )
        obligations = PaymentObligation.objects.filter(prn__iexact=query).select_related('service__ministry', 'payer')

    return render(request, 'records/citizen_portal.html', {
        'services': ServiceItem.objects.filter(is_active=True, ministry__is_active=True).select_related('ministry'),
        'branches': PostOfficeBranch.objects.filter(is_operational=True),
        'query': query,
        'searched': bool(query),
        'inquiry_results': receipts,
        'obligation_results': obligations,
    })


def ers_admin_portal(request):
    if request.method == 'POST' and request.POST.get('action') == 'execute_reconciliation':
        batch = reconcile(
            officer=request.POST.get('officer_name', ''),
            notes=request.POST.get('notes', ''),
        )
        if batch is None:
            messages.info(request, 'All collected revenue has already been reconciled.')
        else:
            messages.success(request, f'Batch {batch.batch_number} reconciled {batch.total_transactions} payments totaling E{batch.total_amount_collected:,.2f}.')
        return redirect('ers_admin_portal')

    pending = PaymentTransaction.objects.filter(status='ACCEPTED', reconciled_with_ers=False).select_related(
        'obligation__service__ministry', 'obligation__payer', 'branch'
    ).order_by('-payment_timestamp')
    return render(request, 'records/ers_admin_portal.html', {
        'unreconciled_txns': pending,
        'unreconciled_sum': pending.aggregate(total=Sum('amount_accepted'))['total'] or Decimal('0.00'),
        'unreconciled_count': pending.count(),
        'batches': ERSReconciliationBatch.objects.all(),
    })

def ministry_gateway(request):
    ministry_code = request.GET.get('ministry', 'MHA')
    if request.method == 'POST' and request.POST.get('action') == 'update_status':
        try:
            receipt = update_ministry_status(
                receipt_id=int(request.POST.get('receipt_id') or 0),
                ministry_code=ministry_code,
                new_status=request.POST.get('status', ''),
            )
        except (WorkflowError, ValueError) as exc:
            messages.error(request, str(exc))
        else:
            messages.success(request, f'Receipt {receipt.receipt_number}: {receipt.get_ministry_ack_status_display()}.')
        return redirect(f'{request.path}?ministry={ministry_code}')

    receipts = OfficialReceipt.objects.filter(
        transaction__obligation__service__ministry__code__iexact=ministry_code
    ).select_related(
        'transaction__obligation__service', 'transaction__obligation__payer', 'transaction__branch'
    ).order_by('-issued_at')
    return render(request, 'records/ministry_gateway.html', {
        'ministries': Ministry.objects.filter(is_active=True),
        'selected_ministry': ministry_code,
        'receipts': receipts,
    })

def dfd_visualizer(request):
    return render(request, 'records/dfd_visualizer.html')


def api_sandbox(request):
    return render(request, 'records/api_sandbox.html')


def export_transactions_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="Eswatini_Revenue_Transactions_{timezone.now().strftime("%Y%m%d")}.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Transaction Ref', 'PRN', 'Receipt Number', 'Date & Time',
        'Ministry', 'Service', 'Payer Name', 'Payer ID',
        'Post Office Branch', 'Region', 'Payment Method',
        'Amount Tendered (SZL)', 'Amount Accepted (SZL)', 'Change (SZL)',
        'Status', 'Reconciled with ERS', 'Reconciliation Batch'
    ])

    txns = PaymentTransaction.objects.select_related(
        'obligation', 'obligation__service', 'obligation__service__ministry',
        'obligation__payer', 'branch', 'receipt', 'reconciliation_batch'
    ).order_by('-payment_timestamp')

    for t in txns:
        writer.writerow([
            t.transaction_reference,
            t.obligation.prn,
            t.receipt.receipt_number if hasattr(t, 'receipt') else 'N/A',
            t.payment_timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            t.obligation.service.ministry.name,
            t.obligation.service.name,
            t.obligation.payer.full_name,
            t.obligation.payer.identifier_number,
            t.branch.name,
            t.branch.get_region_display(),
            t.get_payment_method_display(),
            t.amount_tendered,
            t.amount_accepted,
            t.change_returned,
            t.get_status_display(),
            'Yes' if t.reconciled_with_ers else 'No',
            t.reconciliation_batch.batch_number if t.reconciliation_batch else 'Pending'
        ])

    return response
