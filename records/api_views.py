from rest_framework import status, views, viewsets
from rest_framework.response import Response
from rest_framework.decorators import action
from .workflow import Tender, WorkflowError, collect_payment, reconcile
from django.db.models import Sum, Count, Q
from django.utils import timezone
from decimal import Decimal

from .models import (
    Ministry,
    ServiceItem,
    PostOfficeBranch,
    PaymentObligation,
    PaymentTransaction,
    OfficialReceipt,
    ERSReconciliationBatch,
)
from .serializers import (
    MinistrySerializer,
    ServiceItemSerializer,
    PostOfficeBranchSerializer,
    PaymentObligationSerializer,
    PaymentTransactionSerializer,
    OfficialReceiptSerializer,
    ProcessPaymentInputSerializer,
    ERSReconciliationBatchSerializer,
)


class AuthContextView(views.APIView):
    def get(self, request):
        role = request.session.get('user_role', 'EPTC_STAFF')
        branch_id = request.session.get('branch_id', None)
        active_branch = None
        if branch_id:
            try:
                active_branch = PostOfficeBranchSerializer(PostOfficeBranch.objects.get(pk=branch_id)).data
            except PostOfficeBranch.DoesNotExist:
                pass
        if not active_branch:
            first_branch = PostOfficeBranch.objects.filter(is_operational=True).first()
            if first_branch:
                active_branch = PostOfficeBranchSerializer(first_branch).data

        return Response({
            "status": "session_context",
            "role": role,
            "roles_available": [
                {"code": "EPTC_STAFF", "label": "EPTC Post Office Counter Staff (Teller)"},
                {"code": "ERS_OFFICER", "label": "Eswatini Revenue Service (ERS) Revenue Administrator"},
                {"code": "MINISTRY_OFFICER", "label": "Government Ministry Officer (Home Affairs / Commerce / Transport)"},
                {"code": "CITIZEN", "label": "Citizen / Business Portal User"},
            ],
            "active_branch": active_branch,
            "system": "Eswatini Government Revenue Collection System (Phase II ERS-EPTC Takeover)",
            "statutory_mandate": "Revenue Authority Act 2008 & Eswatini e-Government Strategy",
            "endpoints": {
                "auth": "/api/auth/",
                "services": "/api/services/",
                "payment_process": "/api/payments/process/",
                "payment_verify_prn": "/api/payments/verify-prn/",
                "receipt_lookup": "/api/payments/receipt/",
                "transactions": "/api/transactions/",
                "reports": "/api/reports/",
                "admin": "/api/admin/",
            }
        })

    def post(self, request):
        new_role = request.data.get('role', 'EPTC_STAFF')
        valid_roles = {'EPTC_STAFF', 'ERS_OFFICER', 'MINISTRY_OFFICER', 'CITIZEN'}
        if not isinstance(new_role, str) or new_role not in valid_roles:
            return Response({"error": "Select one of the supported demonstration roles."}, status=status.HTTP_400_BAD_REQUEST)
        active_branch_id = None
        if 'branch_id' in request.data:
            try:
                branch_id = int(request.data['branch_id'])
            except (TypeError, ValueError):
                return Response({"error": "Select an operational Post Office branch."}, status=status.HTTP_400_BAD_REQUEST)
            branch = PostOfficeBranch.objects.filter(pk=branch_id, is_operational=True).first()
            if branch is None:
                return Response({"error": "Select an operational Post Office branch."}, status=status.HTTP_400_BAD_REQUEST)
            active_branch_id = branch.pk
        request.session['user_role'] = new_role
        if active_branch_id is not None:
            request.session['branch_id'] = active_branch_id
        return Response({
            "message": f"Demonstration role set to {new_role}",
            "role": new_role
        })


class ServiceCatalogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ServiceItem.objects.filter(is_active=True, ministry__is_active=True).select_related('ministry')
    serializer_class = ServiceItemSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        ministry = self.request.query_params.get('ministry')
        category = self.request.query_params.get('category')
        search = self.request.query_params.get('search') or self.request.query_params.get('q')

        if ministry:
            qs = qs.filter(Q(ministry__code__iexact=ministry) | Q(ministry__id=ministry if ministry.isdigit() else 0))
        if category:
            qs = qs.filter(category__iexact=category)
        if search:
            qs = qs.filter(Q(name__icontains=search) | Q(service_code__icontains=search))
        return qs

    @action(detail=False, methods=['get'])
    def ministries(self, request):
        ministries = Ministry.objects.filter(is_active=True)
        return Response(MinistrySerializer(ministries, many=True).data)

    @action(detail=False, methods=['get'])
    def branches(self, request):
        branches = PostOfficeBranch.objects.filter(is_operational=True)
        return Response(PostOfficeBranchSerializer(branches, many=True).data)


class PaymentProcessingView(views.APIView):
    def post(self, request):
        serializer = ProcessPaymentInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            payment, receipt = collect_payment(Tender(
                branch_id=data['branch_id'],
                service_id=data.get('service_id'),
                prn=data.get('prn', ''),
                amount=data['amount_tendered'],
                method=data['payment_method'],
                teller_name=data.get('teller_name', 'EPTC Teller'),
                teller_username=data.get('teller_username', 'eptc.teller'),
                token=data.get('payer_payment_token', ''),
                payer_name=data.get('payer_name', ''),
                payer_id_type=data.get('payer_id_type', 'NATIONAL_ID'),
                payer_id_number=data.get('payer_id_number', ''),
                payer_phone=data.get('payer_phone', ''),
            ))
        except WorkflowError as exc:
            payload = {'status': exc.code, 'message': exc.message}
            if exc.required_amount is not None:
                payload['required_amount'] = float(exc.required_amount)
            if exc.shortfall is not None:
                payload['shortfall'] = float(exc.shortfall)
            return Response(payload, status=exc.http_status)

        return Response({
            'status': 'SUCCESS',
            'message': 'Payment collected and official receipt issued.',
            'transaction': PaymentTransactionSerializer(payment).data,
            'receipt': OfficialReceiptSerializer(receipt).data,
            'change_returned': float(payment.change_returned),
            'ministry_notification': {
                'ministry': payment.obligation.service.ministry.name,
                'service_code': payment.obligation.service.service_code,
                'status': 'DELIVERED_TO_GATEWAY',
            },
        }, status=status.HTTP_201_CREATED)


class PaymentReferenceView(views.APIView):
    def get(self, request):
        prn = request.query_params.get('prn', '').strip()
        if not prn:
            return Response({'error': "Missing 'prn' parameter."}, status=400)
        obligation = PaymentObligation.objects.select_related('service__ministry', 'payer').filter(prn__iexact=prn).first()
        if obligation is None:
            return Response({'error': 'Payment reference not found.'}, status=404)
        return Response(PaymentObligationSerializer(obligation).data)


class ReceiptLookupView(views.APIView):
    def get(self, request):
        number = request.query_params.get('number', '').strip()
        if not number:
            return Response({'error': "Missing 'number' parameter."}, status=400)
        receipt = OfficialReceipt.objects.select_related(
            'transaction__obligation__service__ministry',
            'transaction__obligation__payer', 'transaction__branch'
        ).filter(receipt_number__iexact=number).first()
        if receipt is None:
            return Response({'error': 'Official receipt not found.'}, status=404)
        return Response(OfficialReceiptSerializer(receipt).data)


class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PaymentTransaction.objects.select_related(
        'obligation', 'obligation__service', 'obligation__service__ministry',
        'obligation__payer', 'branch', 'receipt'
    ).order_by('-payment_timestamp')
    serializer_class = PaymentTransactionSerializer

    def get_queryset(self):
        qs = super().get_queryset()
        branch_id = self.request.query_params.get('branch')
        ministry = self.request.query_params.get('ministry')
        reconciled = self.request.query_params.get('reconciled')
        method = self.request.query_params.get('method')
        q = self.request.query_params.get('q')

        if branch_id:
            qs = qs.filter(branch_id=branch_id)
        if ministry:
            qs = qs.filter(obligation__service__ministry__code__iexact=ministry)
        if reconciled is not None:
            is_rec = reconciled.lower() in ['true', '1', 'yes']
            qs = qs.filter(reconciled_with_ers=is_rec)
        if method:
            qs = qs.filter(payment_method__iexact=method)
        if q:
            qs = qs.filter(
                Q(transaction_reference__icontains=q) |
                Q(obligation__prn__icontains=q) |
                Q(obligation__payer__identifier_number__icontains=q) |
                Q(obligation__payer__full_name__icontains=q) |
                Q(receipt__receipt_number__icontains=q)
            )
        return qs


class ReportsView(views.APIView):
    def get(self, request):
        total_revenue = PaymentTransaction.objects.filter(status='ACCEPTED').aggregate(
            total=Sum('amount_accepted')
        )['total'] or Decimal('0.00')

        total_txns = PaymentTransaction.objects.filter(status='ACCEPTED').count()

        ministry_stats = list(
            PaymentTransaction.objects.filter(status='ACCEPTED')
            .values('obligation__service__ministry__name', 'obligation__service__ministry__code')
            .annotate(
                total_amount=Sum('amount_accepted'),
                count=Count('id')
            )
            .order_by('-total_amount')
        )

        branch_stats = list(
            PaymentTransaction.objects.filter(status='ACCEPTED')
            .values('branch__name', 'branch__region')
            .annotate(
                total_amount=Sum('amount_accepted'),
                count=Count('id')
            )
            .order_by('-total_amount')[:10]
        )

        method_stats = list(
            PaymentTransaction.objects.filter(status='ACCEPTED')
            .values('payment_method')
            .annotate(
                total_amount=Sum('amount_accepted'),
                count=Count('id')
            )
            .order_by('-total_amount')
        )

        reconciled_amount = PaymentTransaction.objects.filter(
            status='ACCEPTED', reconciled_with_ers=True
        ).aggregate(total=Sum('amount_accepted'))['total'] or Decimal('0.00')

        unreconciled_amount = PaymentTransaction.objects.filter(
            status='ACCEPTED', reconciled_with_ers=False
        ).aggregate(total=Sum('amount_accepted'))['total'] or Decimal('0.00')

        unreconciled_count = PaymentTransaction.objects.filter(
            status='ACCEPTED', reconciled_with_ers=False
        ).count()

        return Response({
            "summary": {
                "total_revenue_collected_szl": float(total_revenue),
                "total_transactions_count": total_txns,
                "reconciled_revenue_szl": float(reconciled_amount),
                "unreconciled_revenue_szl": float(unreconciled_amount),
                "pending_reconciliation_count": unreconciled_count,
            },
            "by_ministry": ministry_stats,
            "by_branch": branch_stats,
            "by_payment_method": method_stats,
            "reporting_period": {
                "generated_at": timezone.now().isoformat(),
                "time_zone": "Africa/Mbabane"
            }
        })


class AdminAdministrationView(views.APIView):
    def get(self, request):
        batches = ERSReconciliationBatch.objects.all()[:15]
        unreconciled = PaymentTransaction.objects.filter(status='ACCEPTED', reconciled_with_ers=False)
        pending_amount = unreconciled.aggregate(total=Sum('amount_accepted'))['total'] or Decimal('0.00')

        return Response({
            "ers_administration": "ERS Non-Tax Centralised Revenue Administration",
            "statutory_mandate": "Revenue Authority Act, 2008 (as amended)",
            "pending_reconciliation": {
                "transaction_count": unreconciled.count(),
                "pending_amount_szl": float(pending_amount),
            },
            "recent_batches": ERSReconciliationBatchSerializer(batches, many=True).data,
            "government_general_account": "Eswatini Government General Account (Central Bank of Eswatini)",
        })

    def post(self, request):
        batch = reconcile(
            officer=request.data.get('officer_name', ''),
            notes=request.data.get('reconciliation_notes', ''),
        )
        if batch is None:
            return Response({'message': 'All current transactions are already reconciled.', 'reconciled_count': 0})
        return Response({
            'status': 'RECONCILED',
            'message': f'Reconciled {batch.total_transactions} transactions totaling E{batch.total_amount_collected:,.2f}.',
            'batch': ERSReconciliationBatchSerializer(batch).data,
        }, status=status.HTTP_201_CREATED)
