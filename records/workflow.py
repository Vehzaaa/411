from dataclasses import dataclass
from decimal import Decimal
from uuid import uuid4

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from .models import (
    CitizenProfile,
    ERSReconciliationBatch,
    OfficialReceipt,
    PaymentObligation,
    PaymentTransaction,
    PostOfficeBranch,
    ServiceItem,
    SystemAuditLog,
)


@dataclass(frozen=True, slots=True)
class WorkflowError(Exception):
    message: str
    code: str = "INVALID_REQUEST"
    http_status: int = 400
    required_amount: Decimal | None = None
    shortfall: Decimal | None = None

    def __str__(self) -> str:
        return self.message


@dataclass(frozen=True, slots=True)
class Tender:
    branch_id: int
    amount: Decimal
    method: str
    teller_name: str
    teller_username: str
    token: str = ""
    prn: str = ""
    service_id: int | None = None
    payer_name: str = ""
    payer_id_type: str = "NATIONAL_ID"
    payer_id_number: str = ""
    payer_phone: str = ""


def _active_branch(branch_id: int) -> PostOfficeBranch:
    branch = PostOfficeBranch.objects.filter(pk=branch_id, is_operational=True).first()
    if branch is None:
        raise WorkflowError("Select an operational Post Office branch.", "INVALID_BRANCH", 404)
    return branch


def _active_service(service_id: int | None) -> ServiceItem:
    service = ServiceItem.objects.select_related("ministry").filter(
        pk=service_id, is_active=True, ministry__is_active=True
    ).first()
    if service is None:
        raise WorkflowError("Select an active Government service.", "INVALID_SERVICE", 404)
    return service


def _payer(name: str, id_type: str, number: str, phone: str) -> CitizenProfile:
    name, number = name.strip(), number.strip()
    if not name or not number or not phone.strip():
        raise WorkflowError("Payer name, identifier, and phone are required.")
    if id_type not in dict(CitizenProfile.ID_TYPE_CHOICES):
        raise WorkflowError("Select a valid identification type.")
    payer, _ = CitizenProfile.objects.get_or_create(
        identification_type=id_type,
        identifier_number=number,
        defaults={"full_name": name, "cellphone": phone.strip()},
    )
    if payer.full_name.casefold() != name.casefold():
        raise WorkflowError("That identifier belongs to a different payer.", "PAYER_MISMATCH", 409)
    return payer


@transaction.atomic
def capture_request(*, service_id: int, payer_name: str, payer_id_type: str,
                    payer_id_number: str, payer_phone: str,
                    branch: PostOfficeBranch | None = None) -> PaymentObligation:
    service = _active_service(service_id)
    payer = _payer(payer_name, payer_id_type, payer_id_number, payer_phone)
    return PaymentObligation.objects.create(
        service=service,
        payer=payer,
        originating_branch=branch,
        amount_due=service.fee_amount,
        notes="Citizen self-service request" if branch is None else f"Counter request at {branch.name}",
    )


@transaction.atomic
def collect_payment(tender: Tender) -> tuple[PaymentTransaction, OfficialReceipt]:
    branch = _active_branch(tender.branch_id)
    if tender.method not in dict(PaymentTransaction.PAYMENT_METHOD_CHOICES):
        raise WorkflowError("Select a supported payment method.")
    if tender.amount <= 0:
        raise WorkflowError("The tendered amount must be positive.")

    if tender.prn:
        obligation = PaymentObligation.objects.select_for_update().select_related(
            "service", "service__ministry", "payer"
        ).filter(prn=tender.prn.strip()).first()
        if obligation is None:
            raise WorkflowError("Payment reference number not found.", "UNKNOWN_PRN", 404)
        if obligation.status != "PENDING" or PaymentTransaction.objects.filter(obligation=obligation).exists():
            raise WorkflowError("This payment reference is no longer payable.", "ALREADY_PROCESSED", 409)
        if not obligation.service.is_active or not obligation.service.ministry.is_active:
            raise WorkflowError("The requested service is no longer active.", "INACTIVE_SERVICE", 409)
    else:
        service = _active_service(tender.service_id)
        obligation = None

    due = obligation.amount_due if obligation else service.fee_amount
    if tender.amount < due:
        raise WorkflowError(
            f"Payment rejected. E{tender.amount:,.2f} is less than the E{due:,.2f} fee.",
            "FLAGGED_UNDERPAYMENT", 422, due, due - tender.amount,
        )
    if tender.method != "CASH" and tender.amount != due:
        raise WorkflowError("Electronic payments must match the exact fee.", "AMOUNT_MISMATCH", 422, due)

    if obligation is None:
        obligation = capture_request(
            service_id=service.pk,
            payer_name=tender.payer_name,
            payer_id_type=tender.payer_id_type,
            payer_id_number=tender.payer_id_number,
            payer_phone=tender.payer_phone,
            branch=branch,
        )

    change = tender.amount - due if tender.method == "CASH" else Decimal("0.00")
    reference = PaymentTransaction.generate_reference()
    payment = PaymentTransaction.objects.create(
        transaction_reference=reference,
        obligation=obligation,
        branch=branch,
        teller_username=tender.teller_username.strip() or "eptc.teller",
        teller_name=tender.teller_name.strip() or "EPTC Teller",
        payment_method=tender.method,
        payer_payment_token=tender.token.strip(),
        amount_tendered=tender.amount,
        amount_accepted=due,
        change_returned=change,
        status="ACCEPTED",
        validation_notes=f"Fee {obligation.service.service_code} paid in full.",
    )
    obligation.status = "PAID"
    obligation.save(update_fields=["status", "updated_at"])
    receipt_number = OfficialReceipt.generate_receipt_number()
    receipt = OfficialReceipt.objects.create(
        receipt_number=receipt_number,
        transaction=payment,
        qr_verification_token=f"SZ-GOV-ERS-EPTC:{receipt_number}:{reference}:{due}",
        ministry_notification_sent=True,
        ministry_ack_status="DELIVERED",
    )
    SystemAuditLog.objects.create(
        actor=payment.teller_username,
        role="EPTC_TELLER",
        action="PAYMENT_COLLECTED_RECEIPT_ISSUED",
        details=f"{reference} | {obligation.prn} | {receipt_number} | E{due:,.2f}",
    )
    return payment, receipt


@transaction.atomic
def reconcile(*, officer: str, notes: str = "") -> ERSReconciliationBatch | None:
    pending = PaymentTransaction.objects.select_for_update().filter(
        status="ACCEPTED", reconciled_with_ers=False
    )
    count = pending.count()
    if not count:
        return None
    total = pending.aggregate(total=Sum("amount_accepted"))["total"] or Decimal("0.00")
    now = timezone.now()
    batch = ERSReconciliationBatch.objects.create(
        batch_number=f"ERS-RECON-{now:%Y%m%d}-{uuid4().hex[:8].upper()}",
        created_by_officer=officer.strip() or "ERS Revenue Officer",
        total_transactions=count,
        total_amount_collected=total,
        status="RECONCILED",
        reconciliation_notes=notes.strip(),
        settled_at=now,
    )
    pending.update(reconciled_with_ers=True, reconciled_at=now, reconciliation_batch=batch)
    SystemAuditLog.objects.create(
        actor=batch.created_by_officer,
        role="ERS_ADMINISTRATOR",
        action="ERS_BATCH_RECONCILED",
        details=f"{batch.batch_number} | {count} transactions | E{total:,.2f}",
    )
    return batch


@transaction.atomic
def update_ministry_status(*, receipt_id: int, ministry_code: str, new_status: str) -> OfficialReceipt:
    if new_status not in {"ACKNOWLEDGED", "SERVICE_ISSUED"}:
        raise WorkflowError("Select a valid ministry status.")
    receipt = OfficialReceipt.objects.select_for_update().select_related(
        "transaction__obligation__service__ministry"
    ).filter(pk=receipt_id, transaction__obligation__service__ministry__code__iexact=ministry_code).first()
    if receipt is None:
        raise WorkflowError("Receipt not found for the selected ministry.", "UNKNOWN_RECEIPT", 404)
    if receipt.ministry_ack_status == "SERVICE_ISSUED":
        raise WorkflowError("This service has already been issued.", "ALREADY_FULFILLED", 409)
    receipt.ministry_ack_status = new_status
    receipt.save(update_fields=["ministry_ack_status"])
    if new_status == "SERVICE_ISSUED":
        obligation = receipt.transaction.obligation
        obligation.status = "FULFILLED"
        obligation.save(update_fields=["status", "updated_at"])
    SystemAuditLog.objects.create(
        actor="Ministry Verification Desk",
        role="MINISTRY_OFFICER",
        action="MINISTRY_ACK_UPDATED",
        details=f"{receipt.receipt_number} | {new_status}",
    )
    return receipt
