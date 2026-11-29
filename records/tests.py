from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from decimal import Decimal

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
from .workflow import Tender, WorkflowError, collect_payment, reconcile, update_ministry_status


class RevenueCollectionModelTests(TestCase):
    def setUp(self):
        self.ministry = Ministry.objects.create(
            code="MHA",
            name="Ministry of Home Affairs",
            department="Civil Registration & Passports",
            system_endpoint="https://giyh.gov.sz/api/v1/mha/"
        )
        self.service = ServiceItem.objects.create(
            ministry=self.ministry,
            service_code="MHA-PASS-STD",
            name="Standard Passport Application (32 Pages)",
            category="TRAVEL_DOCS",
            fee_amount=Decimal("500.00"),
            ers_item_code="ERS-NTAX-MHA-001",
            requirements_summary="National ID, Birth Certificate, 2 photos",
            processing_time_days=5
        )
        self.branch = PostOfficeBranch.objects.create(
            branch_code="EPTC-MBAB-01",
            name="Mbabane Main Post Office",
            region="HHOHHO",
            physical_location="Corner of Dzeliwe & Mdada St",
            teller_workstations=5
        )
        self.payer = CitizenProfile.objects.create(
            identification_type="NATIONAL_ID",
            identifier_number="9901015100011",
            full_name="Sipho Themba Dlamini",
            cellphone="+268 7612 3456"
        )

    def test_process_1_capture_service_request(self):
        obligation = PaymentObligation.objects.create(
            service=self.service,
            payer=self.payer,
            originating_branch=self.branch,
            amount_due=self.service.fee_amount
        )
        self.assertTrue(obligation.prn.startswith("PRN-"))
        self.assertEqual(obligation.status, "PENDING")
        self.assertEqual(obligation.amount_due, Decimal("500.00"))

    def test_process_2_payment_underpayment_and_acceptance(self):
        obligation = PaymentObligation.objects.create(
            service=self.service,
            payer=self.payer,
            originating_branch=self.branch,
            amount_due=self.service.fee_amount
        )

        insufficient_tender = Decimal("400.00")
        self.assertTrue(insufficient_tender < obligation.amount_due)

        tendered = Decimal("550.00")
        accepted = obligation.amount_due
        change = tendered - accepted

        payment_txn = PaymentTransaction.objects.create(
            transaction_reference="TXN-EPTC-TEST-001",
            obligation=obligation,
            branch=self.branch,
            teller_username="eptc.teller",
            teller_name="Nomsa Dlamini",
            payment_method="CASH",
            payer_payment_token="CASH-DRAWER-1",
            amount_tendered=tendered,
            amount_accepted=accepted,
            change_returned=change,
            status="ACCEPTED"
        )
        obligation.status = "PAID"
        obligation.save()

        is_match, note = payment_txn.check_obligation_match()
        self.assertTrue(is_match)
        self.assertEqual(payment_txn.change_returned, Decimal("50.00"))

        receipt = OfficialReceipt.objects.create(
            receipt_number="EPTC-REC-2026-TEST01",
            transaction=payment_txn,
            qr_verification_token="SZ-TEST-TOKEN-01",
            ministry_notification_sent=True,
            ministry_ack_status="DELIVERED"
        )
        self.assertEqual(receipt.transaction.obligation.status, "PAID")
        self.assertTrue(receipt.ministry_notification_sent)

    def test_process_3_ers_reconciliation_batch(self):
        obligation = PaymentObligation.objects.create(
            service=self.service,
            payer=self.payer,
            originating_branch=self.branch,
            amount_due=self.service.fee_amount,
            status="PAID"
        )
        txn = PaymentTransaction.objects.create(
            transaction_reference="TXN-EPTC-RECON-01",
            obligation=obligation,
            branch=self.branch,
            amount_tendered=Decimal("500.00"),
            amount_accepted=Decimal("500.00"),
            status="ACCEPTED",
            reconciled_with_ers=False
        )

        batch = ERSReconciliationBatch.objects.create(
            batch_number="ERS-RECON-BATCH-99",
            created_by_officer="ERS Officer Mabuza",
            total_transactions=1,
            total_amount_collected=Decimal("500.00"),
            status="CREDITED_TO_GENERAL_ACCOUNT",
            govt_general_account_ref="TREASURY-GEN-SZ-202610-TEST"
        )
        txn.reconciled_with_ers = True
        txn.reconciliation_batch = batch
        txn.save()

        self.assertTrue(txn.reconciled_with_ers)
        self.assertEqual(txn.reconciliation_batch.govt_general_account_ref, "TREASURY-GEN-SZ-202610-TEST")

    def test_browser_flow_runs_from_prn_to_ministry_fulfillment(self):
        response = self.client.post('/citizen/', {
            'action': 'generate_prn',
            'service_id': self.service.pk,
            'full_name': self.payer.full_name,
            'id_type': self.payer.identification_type,
            'id_number': self.payer.identifier_number,
            'phone': self.payer.cellphone,
        })
        self.assertEqual(response.status_code, 302)
        obligation = PaymentObligation.objects.latest('created_at')
        self.assertIn(obligation.prn, response['Location'])

        response = self.client.post('/counter/', {
            'action': 'process_payment',
            'branch_id': self.branch.pk,
            'service_id': '',
            'prn': obligation.prn,
            'payment_method': 'CASH',
            'amount_tendered': str(obligation.amount_due),
            'teller_name': 'Audit Teller',
        })
        self.assertEqual(response.status_code, 302)
        payment = PaymentTransaction.objects.get(obligation=obligation)
        receipt = OfficialReceipt.objects.get(transaction=payment)

        response = self.client.post('/ers-admin/', {
            'action': 'execute_reconciliation',
            'officer_name': 'Audit Officer',
            'notes': 'Browser flow reconciliation',
        })
        self.assertEqual(response.status_code, 302)
        payment.refresh_from_db()
        self.assertTrue(payment.reconciled_with_ers)
        self.assertEqual(payment.reconciliation_batch.status, 'RECONCILED')

        response = self.client.post(
            f'/ministry-gateway/?ministry={self.ministry.code}',
            {'action': 'update_status', 'receipt_id': receipt.pk, 'status': 'SERVICE_ISSUED'},
        )
        self.assertEqual(response.status_code, 302)
        obligation.refresh_from_db()
        receipt.refresh_from_db()
        self.assertEqual(obligation.status, 'FULFILLED')
        self.assertEqual(receipt.ministry_ack_status, 'SERVICE_ISSUED')


class RevenueWorkflowServiceTests(TestCase):
    """Tests the shared workflow functions used by both browser and REST views."""

    def setUp(self):
        self.ministry = Ministry.objects.create(
            code="MHA-WF",
            name="Ministry of Home Affairs",
        )
        self.service = ServiceItem.objects.create(
            ministry=self.ministry,
            service_code="MHA-WF-PASS",
            name="Workflow Test Passport",
            category="TRAVEL_DOCS",
            fee_amount=Decimal("500.00"),
            ers_item_code="ERS-WF-001",
            requirements_summary="National ID and photographs",
        )
        self.branch = PostOfficeBranch.objects.create(
            branch_code="EPTC-WF-01",
            name="Workflow Test Post Office",
            region="HHOHHO",
            physical_location="Test address",
        )
        self.payer = CitizenProfile.objects.create(
            identification_type="NATIONAL_ID",
            identifier_number="9901015100789",
            full_name="Workflow Test Citizen",
            cellphone="+268 7600 0789",
        )

    def make_tender(self, **overrides):
        values = {
            "branch_id": self.branch.pk,
            "amount": Decimal("500.00"),
            "method": "CASH",
            "teller_name": "Workflow Test Teller",
            "teller_username": "workflow.teller",
            "service_id": self.service.pk,
            "payer_name": self.payer.full_name,
            "payer_id_type": self.payer.identification_type,
            "payer_id_number": self.payer.identifier_number,
            "payer_phone": self.payer.cellphone,
        }
        values.update(overrides)
        return Tender(**values)

    def test_cash_overpayment_returns_only_the_correct_change(self):
        payment, receipt = collect_payment(
            self.make_tender(amount=Decimal("550.00"))
        )

        self.assertEqual(payment.amount_accepted, Decimal("500.00"))
        self.assertEqual(payment.amount_tendered, Decimal("550.00"))
        self.assertEqual(payment.change_returned, Decimal("50.00"))
        self.assertEqual(receipt.transaction_id, payment.pk)
        self.assertEqual(payment.obligation.status, "PAID")

    def test_underpayment_does_not_create_payment_or_obligation(self):
        with self.assertRaises(WorkflowError) as raised:
            collect_payment(self.make_tender(amount=Decimal("499.99")))

        self.assertEqual(raised.exception.code, "FLAGGED_UNDERPAYMENT")
        self.assertEqual(PaymentTransaction.objects.count(), 0)
        self.assertEqual(PaymentObligation.objects.count(), 0)
        self.assertEqual(OfficialReceipt.objects.count(), 0)

    def test_electronic_overpayment_is_rejected(self):
        with self.assertRaises(WorkflowError) as raised:
            collect_payment(self.make_tender(
                method="MOMO",
                amount=Decimal("500.01"),
            ))

        self.assertEqual(raised.exception.code, "AMOUNT_MISMATCH")
        self.assertFalse(PaymentTransaction.objects.exists())

    def test_inactive_branch_is_rejected(self):
        self.branch.is_operational = False
        self.branch.save(update_fields=["is_operational"])

        with self.assertRaises(WorkflowError) as raised:
            collect_payment(self.make_tender())

        self.assertEqual(raised.exception.code, "INVALID_BRANCH")
        self.assertFalse(PaymentTransaction.objects.exists())

    def test_inactive_service_is_rejected(self):
        self.service.is_active = False
        self.service.save(update_fields=["is_active"])

        with self.assertRaises(WorkflowError) as raised:
            collect_payment(self.make_tender())

        self.assertEqual(raised.exception.code, "INVALID_SERVICE")
        self.assertFalse(PaymentTransaction.objects.exists())

    def test_existing_prn_can_only_be_paid_once(self):
        obligation = PaymentObligation.objects.create(
            service=self.service,
            payer=self.payer,
            originating_branch=self.branch,
            amount_due=self.service.fee_amount,
        )
        first_payment, _ = collect_payment(self.make_tender(
            prn=obligation.prn,
            service_id=None,
            payer_name="",
            payer_id_type="NATIONAL_ID",
            payer_id_number="",
            payer_phone="",
        ))

        self.assertEqual(first_payment.obligation_id, obligation.pk)
        with self.assertRaises(WorkflowError) as raised:
            collect_payment(self.make_tender(
                prn=obligation.prn,
                service_id=None,
                payer_name="",
                payer_id_number="",
                payer_phone="",
            ))

        self.assertEqual(raised.exception.code, "ALREADY_PROCESSED")
        self.assertEqual(PaymentTransaction.objects.filter(obligation=obligation).count(), 1)
        self.assertEqual(OfficialReceipt.objects.filter(transaction__obligation=obligation).count(), 1)

    def test_reconciliation_creates_batch_and_is_idempotent(self):
        payment_one, _ = collect_payment(self.make_tender())
        payment_two, _ = collect_payment(self.make_tender(
            amount=Decimal("500.00"),
            payer_name="Second Workflow Citizen",
            payer_id_number="9901015100790",
        ))

        batch = reconcile(officer="ERS Test Officer", notes="Automated workflow test")

        self.assertIsNotNone(batch)
        self.assertEqual(batch.total_transactions, 2)
        self.assertEqual(batch.total_amount_collected, Decimal("1000.00"))
        self.assertEqual(batch.status, "RECONCILED")

        payment_one.refresh_from_db()
        payment_two.refresh_from_db()
        self.assertTrue(payment_one.reconciled_with_ers)
        self.assertTrue(payment_two.reconciled_with_ers)
        self.assertEqual(payment_one.reconciliation_batch_id, batch.pk)
        self.assertEqual(payment_two.reconciliation_batch_id, batch.pk)
        self.assertIsNone(reconcile(officer="ERS Test Officer"))

    def test_ministry_issuance_fulfils_obligation_and_logs_action(self):
        payment, receipt = collect_payment(self.make_tender())

        updated = update_ministry_status(
            receipt_id=receipt.pk,
            ministry_code=self.ministry.code,
            new_status="ACKNOWLEDGED",
        )
        self.assertEqual(updated.ministry_ack_status, "ACKNOWLEDGED")

        updated = update_ministry_status(
            receipt_id=receipt.pk,
            ministry_code=self.ministry.code,
            new_status="SERVICE_ISSUED",
        )
        payment.obligation.refresh_from_db()
        self.assertEqual(updated.ministry_ack_status, "SERVICE_ISSUED")
        self.assertEqual(payment.obligation.status, "FULFILLED")
        self.assertTrue(SystemAuditLog.objects.filter(
            action="MINISTRY_ACK_UPDATED",
            details__contains=receipt.receipt_number,
        ).exists())

    def test_ministry_cannot_update_receipt_for_another_ministry(self):
        _, receipt = collect_payment(self.make_tender())

        with self.assertRaises(WorkflowError) as raised:
            update_ministry_status(
                receipt_id=receipt.pk,
                ministry_code="MCIT",
                new_status="ACKNOWLEDGED",
            )

        self.assertEqual(raised.exception.code, "UNKNOWN_RECEIPT")
        receipt.refresh_from_db()
        self.assertEqual(receipt.ministry_ack_status, "DELIVERED")


class RevenueCollectionAPITests(APITestCase):
    def setUp(self):
        self.ministry = Ministry.objects.create(
            code="MCIT",
            name="Ministry of Commerce, Industry and Trade",
            department="Registrar of Companies"
        )
        self.service = ServiceItem.objects.create(
            ministry=self.ministry,
            service_code="MCIT-CMP-REG",
            name="Company Registration (Form J)",
            category="BUSINESS_LIC",
            fee_amount=Decimal("650.00"),
            ers_item_code="ERS-NTAX-MCIT-101",
            requirements_summary="Articles of Association, Director PINs"
        )
        self.branch = PostOfficeBranch.objects.create(
            branch_code="EPTC-MANZ-01",
            name="Manzini Main Post Office",
            region="MANZINI",
            physical_location="Nkoseluhlaza Street"
        )

    def test_api_auth_context(self):
        response = self.client.get('/api/auth/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("role", response.data)
        self.assertIn("endpoints", response.data)
        self.assertEqual(response.data['status'], 'session_context')

        rejected_role = self.client.post('/api/auth/', {'role': 'SUPERUSER'}, format='json')
        self.assertEqual(rejected_role.status_code, status.HTTP_400_BAD_REQUEST)

    def test_api_service_catalogue(self):
        response = self.client.get('/api/services/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['service_code'], "MCIT-CMP-REG")

    def test_api_payment_processing_underpayment_rejected(self):
        payload = {
            "branch_id": self.branch.id,
            "service_id": self.service.id,
            "payer_name": "Test Citizen",
            "payer_id_number": "9901015100099",
            "payer_phone": "+268 7600 0000",
            "amount_tendered": "500.00",
            "payment_method": "CASH"
        }
        response = self.client.post('/api/payments/process/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertEqual(response.data['status'], "FLAGGED_UNDERPAYMENT")

    def test_api_payment_processing_success_and_receipt(self):
        payload = {
            "branch_id": self.branch.id,
            "service_id": self.service.id,
            "payer_name": "Nokuthula Shongwe",
            "payer_id_type": "NATIONAL_ID",
            "payer_id_number": "8803156200022",
            "payer_phone": "+268 7823 4567",
            "amount_tendered": "700.00",
            "payment_method": "CASH",
            "teller_username": "eptc.teller",
            "teller_name": "N. Dlamini"
        }
        response = self.client.post('/api/payments/process/', payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['status'], "SUCCESS")
        self.assertEqual(response.data['change_returned'], 50.0)
        self.assertIn("receipt", response.data)

        tx_response = self.client.get('/api/transactions/')
        self.assertEqual(tx_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(tx_response.data), 1)

        rep_response = self.client.get('/api/reports/')
        self.assertEqual(rep_response.status_code, status.HTTP_200_OK)
        self.assertEqual(rep_response.data['summary']['total_revenue_collected_szl'], 650.0)

        admin_recon = self.client.post('/api/admin/', {
            'officer_name': 'ERS Officer Zwane'
        }, format='json')
        self.assertEqual(admin_recon.status_code, status.HTTP_201_CREATED)
        self.assertEqual(admin_recon.data['status'], "RECONCILED")
        self.assertEqual(admin_recon.data['batch']['status'], "RECONCILED")

    def test_prn_and_receipt_lookup_use_get(self):
        payment = self.client.post('/api/payments/process/', {
            'branch_id': self.branch.id,
            'service_id': self.service.id,
            'payer_name': 'Nokuthula Shongwe',
            'payer_id_number': '8803156200022',
            'payer_phone': '+268 7823 4567',
            'payer_phone': '+268 7823 4567',
            'amount_tendered': '650.00',
            'payment_method': 'CASH',
        }, format='json')
        self.assertEqual(payment.status_code, 201)
        prn = payment.data['transaction']['prn']
        number = payment.data['receipt']['receipt_number']
        self.assertEqual(self.client.get('/api/payments/verify-prn/', {'prn': prn}).data['status'], 'PAID')
        self.assertEqual(self.client.get('/api/payments/receipt/', {'number': number}).data['prn'], prn)
        self.assertEqual(self.client.post('/api/payments/process/', {
            'branch_id': self.branch.id,
            'prn': prn,
            'amount_tendered': '650.00',
        }, format='json').status_code, 409)
        self.assertEqual(PaymentTransaction.objects.count(), 1)

    def test_underpayment_does_not_create_an_orphan_obligation(self):
        response = self.client.post('/api/payments/process/', {
            'branch_id': self.branch.id,
            'service_id': self.service.id,
            'payer_name': 'Test Citizen',
            'payer_id_number': '9901015100099',
            'payer_phone': '+268 7600 0000',
            'amount_tendered': '500.00',
            'payment_method': 'CASH',
        }, format='json')
        self.assertEqual(response.status_code, 422)
        self.assertFalse(PaymentObligation.objects.exists())

    def test_electronic_overpayment_is_rejected(self):
        response = self.client.post('/api/payments/process/', {
            'branch_id': self.branch.id,
            'service_id': self.service.id,
            'payer_name': 'Test Citizen',
            'payer_id_number': '9901015100099',
            'payer_phone': '+268 7600 0000',
            'amount_tendered': '700.00',
            'payment_method': 'MOMO',
        }, format='json')
        self.assertEqual(response.status_code, 422)
        self.assertFalse(PaymentTransaction.objects.exists())
