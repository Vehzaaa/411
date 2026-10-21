from django.core.management.base import BaseCommand
from django.utils import timezone
from decimal import Decimal
import uuid
import random

from records.models import (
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


class Command(BaseCommand):
    help = "Seeds initial database with real Eswatini Ministries, Services, 16 EPTC Post Offices, and sample transactions."

    def handle(self, *args, **options):
        self.stdout.write("Initializing Eswatini Government Revenue Collection seed data...")

        mha, _ = Ministry.objects.get_or_create(
            code="MHA",
            defaults={
                "name": "Ministry of Home Affairs",
                "department": "Civil Registration, Immigration & Passports",
                "contact_email": "civilreg@gov.sz",
                "system_endpoint": "https://giyh.gov.sz/api/v1/mha/receipts/"
            }
        )

        mcit, _ = Ministry.objects.get_or_create(
            code="MCIT",
            defaults={
                "name": "Ministry of Commerce, Industry and Trade",
                "department": "Registrar of Companies & Commercial Licensing",
                "contact_email": "commerce@gov.sz",
                "system_endpoint": "https://giyh.gov.sz/api/v1/mcit/receipts/"
            }
        )

        mpwt, _ = Ministry.objects.get_or_create(
            code="MPWT",
            defaults={
                "name": "Ministry of Public Works and Transport",
                "department": "Road Transportation Department (RTD)",
                "contact_email": "transport@gov.sz",
                "system_endpoint": "https://giyh.gov.sz/api/v1/mpwt/receipts/"
            }
        )

        services_data = [
            (mha, "MHA-PASS-STD", "Standard Passport Application (32 Pages)", "TRAVEL_DOCS", "500.00", "ERS-NTAX-MHA-001", "Original National ID, Birth Certificate, 2 passport photos", 5),
            (mha, "MHA-PASS-JUM", "Jumbo Business Passport (64 Pages)", "TRAVEL_DOCS", "800.00", "ERS-NTAX-MHA-002", "National ID, business justification letter, 2 photos", 5),
            (mha, "MHA-TRV-DOC", "Emergency Travel Document", "TRAVEL_DOCS", "300.00", "ERS-NTAX-MHA-003", "National ID, proof of travel urgency", 2),
            (mha, "MHA-REG-BRT", "Civil Registration - Birth Certificate Application", "CIVIL_REG", "50.00", "ERS-NTAX-MHA-004", "Hospital birth notification or clinic card, parent national IDs", 3),
            (mha, "MHA-REG-MAR", "Civil Registration - Marriage Certificate Copy", "CIVIL_REG", "80.00", "ERS-NTAX-MHA-005", "Marriage register reference number, spouse national ID", 2),
            (mha, "MHA-REG-DTH", "Civil Registration - Death Certificate Issue", "CIVIL_REG", "50.00", "ERS-NTAX-MHA-006", "Medical death certificate, informant national ID", 2),
            (mha, "MHA-NAT-ID1", "National Identity Card (First Issue)", "CIVIL_REG", "100.00", "ERS-NTAX-MHA-007", "Birth certificate, chief letter / proof of residency", 7),
            (mha, "MHA-NAT-ID2", "National Identity Card Replacement (Lost/Damaged)", "CIVIL_REG", "150.00", "ERS-NTAX-MHA-008", "Police affidavit report, copy of previous ID", 5),

            (mcit, "MCIT-CMP-REG", "Company Registration (Form J Incorporation)", "BUSINESS_LIC", "650.00", "ERS-NTAX-MCIT-101", "Memorandum & Articles of Association, Director PINs, reservation name", 7),
            (mcit, "MCIT-CMP-RET", "Annual Company Return Submission", "BUSINESS_LIC", "350.00", "ERS-NTAX-MCIT-102", "Company Form C/J, latest audited financials summary", 3),
            (mcit, "MCIT-TRD-LIC", "General Trading Licence Application", "BUSINESS_LIC", "1200.00", "ERS-NTAX-MCIT-103", "Health inspection certificate, lease agreement, police clearance", 14),
            (mcit, "MCIT-TRD-REN", "Trading Licence Annual Renewal", "BUSINESS_LIC", "800.00", "ERS-NTAX-MCIT-104", "Previous trading licence, tax compliance certificate", 5),
            (mcit, "MCIT-LQR-LIC", "Liquor Licence Application (Bottle Store/Bar)", "BUSINESS_LIC", "2500.00", "ERS-NTAX-MCIT-105", "Council approval, publication in Government Gazette, zoning plan", 21),

            (mpwt, "MPWT-DRV-REN", "Driver Licence Card Renewal", "TRANSPORT", "250.00", "ERS-NTAX-MPWT-201", "Current driver licence, eye test certificate, National ID", 3),
            (mpwt, "MPWT-DRV-PRD", "Professional Driving Permit (PrDP - Passengers/Goods)", "TRANSPORT", "350.00", "ERS-NTAX-MPWT-202", "Medical fitness form, valid code C/EC licence, police clearance", 5),
            (mpwt, "MPWT-VEH-REG", "Motor Vehicle Initial Registration", "TRANSPORT", "600.00", "ERS-NTAX-MPWT-203", "Customs clearance certificate, bill of sale, police clearance", 4),
            (mpwt, "MPWT-VEH-DSC", "Annual Vehicle Licence Disc Renewal", "TRANSPORT", "450.00", "ERS-NTAX-MPWT-204", "Vehicle registration book (blue book), roadworthiness certificate", 1),
            (mpwt, "MPWT-VEH-OWN", "Change of Motor Vehicle Ownership", "TRANSPORT", "400.00", "ERS-NTAX-MPWT-205", "Buyer & seller national IDs, signed transfer forms, registration book", 2),
        ]

        for ministry, code, name, cat, fee, ers_code, reqs, days in services_data:
            ServiceItem.objects.update_or_create(
                service_code=code,
                defaults={
                    "ministry": ministry,
                    "name": name,
                    "category": cat,
                    "fee_amount": Decimal(fee),
                    "ers_item_code": ers_code,
                    "requirements_summary": reqs,
                    "processing_time_days": days,
                    "is_active": True
                }
            )

        post_offices = [
            ("EPTC-MBAB-01", "Mbabane Main Post Office", "HHOHHO", "Corner of Dzeliwe & Mdada St, Mbabane CBD", "+268 2405 2000", 6),
            ("EPTC-MBAB-02", "Swazi Plaza Post Office", "HHOHHO", "Swazi Plaza Mall, Ground Floor, Mbabane", "+268 2404 3110", 4),
            ("EPTC-PIGG-01", "Piggs Peak Post Office", "HHOHHO", "Main Road, Piggs Peak Town Council", "+268 2437 1222", 3),
            ("EPTC-BUHL-01", "Buhleni Post Office", "HHOHHO", "Buhleni Commercial Complex, Northern Hhohho", "+268 2431 6005", 2),

            ("EPTC-MANZ-01", "Manzini Main Post Office", "MANZINI", "Nkoseluhlaza Street, Manzini City", "+268 2505 2200", 6),
            ("EPTC-MATS-01", "Matsapha Post Office", "MANZINI", "Matsapha Industrial Site, Complex B", "+268 2518 4100", 4),
            ("EPTC-MANK-01", "Mankayane Post Office", "MANZINI", "Mankayane Town Centre", "+268 2538 8200", 2),
            ("EPTC-BHUN-01", "Bhunya Post Office", "MANZINI", "Bhunya Commercial Area", "+268 2452 6100", 2),

            ("EPTC-SITE-01", "Siteki Post Office", "LUBOMBO", "Jacaranda Avenue, Siteki Town", "+268 2343 4200", 3),
            ("EPTC-SIMU-01", "Simunye Post Office", "LUBOMBO", "Simunye Plaza, Royal Eswatini Sugar Estate", "+268 2383 8100", 3),
            ("EPTC-BIGB-01", "Big Bend Post Office", "LUBOMBO", "Matata Shopping Centre, Big Bend", "+268 2363 6200", 2),
            ("EPTC-LOMA-01", "Lomahasha Post Office", "LUBOMBO", "Lomahasha Border Road Hub", "+268 2323 6050", 2),

            ("EPTC-NHLA-01", "Nhlangano Main Post Office", "SHISELWENI", "5th Street, Nhlangano Commercial Hub", "+268 2207 8200", 4),
            ("EPTC-HLAT-01", "Hlatikulu Post Office", "SHISELWENI", "Prince Arthur Street, Hlatikulu", "+268 2217 6100", 2),
            ("EPTC-HLUT-01", "Hluti Post Office", "SHISELWENI", "Hluti Junction, Southern Shiselweni", "+268 2227 5010", 2),
            ("EPTC-LAVU-01", "Lavumisa Post Office", "SHISELWENI", "Lavumisa Border Post Corridor", "+268 2207 9005", 2),
        ]

        created_branches = []
        for code, name, region, loc, phone, workstations in post_offices:
            branch, _ = PostOfficeBranch.objects.update_or_create(
                branch_code=code,
                defaults={
                    "name": name,
                    "region": region,
                    "physical_location": loc,
                    "contact_phone": phone,
                    "teller_workstations": workstations,
                    "is_operational": True,
                    "rollout_phase": "Phase II (16 EPTC Hubs)"
                }
            )
            created_branches.append(branch)

        citizens_data = [
            ("9901015100011", "NATIONAL_ID", "Sipho Themba Dlamini", "+268 7612 3456", "Mbabane, Zone 4"),
            ("8803156200022", "NATIONAL_ID", "Nokuthula Zanele Shongwe", "+268 7823 4567", "Manzini, Fairview"),
            ("7508205100033", "NATIONAL_ID", "Bongani Patrick Simelane", "+268 7699 8811", "Matsapha, Kwaluseni"),
            ("9211056100044", "NATIONAL_ID", "Lungile Nomcebo Masuku", "+268 7945 1122", "Nhlangano, Mathendele"),
            ("TIN-88941029", "COMPANY_TIN", "Eswatini Logistics & Freight Ltd", "+268 2518 7000", "Matsapha Industrial Site"),
            ("TIN-77209144", "COMPANY_TIN", "Mhlambanyatsi Trading & Enterprises", "+268 2452 8800", "Bhunya Commercial Park"),
            ("A01988234", "PASSPORT", "David Michael Roberts", "+268 7600 4455", "Ezulwini Valley"),
        ]

        created_citizens = []
        for ident, id_type, name, phone, addr in citizens_data:
            c, _ = CitizenProfile.objects.update_or_create(
                identifier_number=ident,
                defaults={
                    "identification_type": id_type,
                    "full_name": name,
                    "cellphone": phone,
                    "residential_address": addr
                }
            )
            created_citizens.append(c)

        all_services = list(ServiceItem.objects.all())
        methods = ['CASH', 'MOMO', 'EMALI', 'CARD']
        tellers = [
            ("N. Dlamini", "eptc.teller1"),
            ("S. Mabuza", "eptc.teller2"),
            ("T. Kunene", "eptc.teller3"),
            ("Z. Nxumalo", "eptc.teller4"),
        ]

        txns_to_reconcile = []
        for i in range(12):
            service = random.choice(all_services)
            payer = random.choice(created_citizens)
            branch = random.choice(created_branches)
            teller_name, teller_user = random.choice(tellers)
            method = random.choice(methods)

            prn = f"PRN-202610-{1000 + i}"
            obligation, _ = PaymentObligation.objects.get_or_create(
                prn=prn,
                defaults={
                    "service": service,
                    "payer": payer,
                    "originating_branch": branch,
                    "amount_due": service.fee_amount,
                    "status": "PAID",
                    "notes": f"Over-the-counter transaction at {branch.name}"
                }
            )

            txn_ref = f"TXN-EPTC-20261021-{2000 + i}"
            payment_txn, created = PaymentTransaction.objects.get_or_create(
                transaction_reference=txn_ref,
                defaults={
                    "obligation": obligation,
                    "branch": branch,
                    "teller_username": teller_user,
                    "teller_name": f"{teller_name} ({branch.name})",
                    "payment_method": method,
                    "payer_payment_token": f"PAY-{random.randint(100000, 999999)}",
                    "amount_tendered": service.fee_amount,
                    "amount_accepted": service.fee_amount,
                    "change_returned": Decimal('0.00'),
                    "status": "ACCEPTED",
                    "validation_notes": f"Fee satisfied for {service.name}.",
                    "reconciled_with_ers": False,
                }
            )

            if created:
                receipt_num = f"EPTC-REC-2026-{88000 + i}"
                qr_token = f"SZ-GOV-ERS-EPTC:{receipt_num}:{txn_ref}:{service.fee_amount}"
                OfficialReceipt.objects.get_or_create(
                    receipt_number=receipt_num,
                    defaults={
                        "transaction": payment_txn,
                        "qr_verification_token": qr_token,
                        "ministry_notification_sent": True,
                        "ministry_ack_status": "DELIVERED"
                    }
                )
                txns_to_reconcile.append(payment_txn)

        if len(txns_to_reconcile) >= 6:
            batch_txns = txns_to_reconcile[:6]
            batch_sum = sum(t.amount_accepted for t in batch_txns)
            batch = ERSReconciliationBatch.objects.create(
                batch_number="ERS-RECON-20261020-B001",
                created_by_officer="ERS Senior Revenue Officer M. Ginindza",
                total_transactions=len(batch_txns),
                total_amount_collected=batch_sum,
                status="CREDITED_TO_GENERAL_ACCOUNT",
                govt_general_account_ref="TREASURY-GEN-SZ-202610-881920",
                reconciliation_notes="Daily settlement from 16 EPTC Post Office network. Funds credited to Eswatini Government General Account at Central Bank.",
                settled_at=timezone.now()
            )

            for t in batch_txns:
                t.reconciled_with_ers = True
                t.reconciled_at = timezone.now()
                t.reconciliation_batch = batch
                t.save()

        SystemAuditLog.objects.create(
            actor="SYSTEM_SETUP",
            role="SYSTEM",
            action="INITIAL_SEED_COMPLETE",
            details="Eswatini Government Revenue Collection System initialized with 16 Post Offices and official fee catalogues."
        )

        self.stdout.write("All Eswatini Revenue Collection seed data populated successfully.")
