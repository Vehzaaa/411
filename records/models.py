from django.db import models
from django.utils import timezone

class PatientRecord(models.Model):
    GENDER_OPTIONS = [
        ('F', 'Female'),
        ('M', 'Male'),
        ('O', 'Other'),
    ]

    cmis_number = models.CharField(max_length=32, unique=True)
    national_id = models.CharField(max_length=20, db_index=True)
    full_name = models.CharField(max_length=120)
    cellphone = models.CharField(max_length=25)
    gender = models.CharField(max_length=1, choices=GENDER_OPTIONS, default='F')
    date_of_birth = models.DateField(null=True, blank=True)
    residential_area = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} ({self.cmis_number})"

    def display_tag(self):
        return f"{self.cmis_number} | NatID: {self.national_id}"


class FacilityVisit(models.Model):
    UNIT_CHOICES = [
        ('OPD', 'Outpatient Department'),
        ('MATERNITY', 'Maternity Unit'),
        ('INPATIENT', 'General Inpatient Unit'),
        ('EMERGENCY', 'Casualty / Emergency'),
    ]

    PATHWAY_CHOICES = [
        ('NURSE_FIRST', 'Nurse Assessment & Triage First'),
        ('DOCTOR_FIRST', 'Direct Doctor Triage'),
    ]

    STAGE_CHOICES = [
        ('RECEPTION', 'Reception & CMIS Registry Search'),
        ('TRIAGE', 'Nurse Triage & Paper Vitals'),
        ('INVESTIGATIONS', 'Investigations (Lab & Radiology)'),
        ('DOCTOR', 'Doctor Consultation & Diagnosis'),
        ('PHARMACY', 'Pharmacy Dispensing Queue'),
        ('COMPLETED', 'Visit Completed / Patient Retained File'),
    ]

    patient = models.ForeignKey(PatientRecord, on_delete=models.CASCADE, related_name='visits')
    facility_name = models.CharField(max_length=120, default='Mbabane Government Hospital')
    unit = models.CharField(max_length=20, choices=UNIT_CHOICES, default='OPD')
    pathway = models.CharField(max_length=20, choices=PATHWAY_CHOICES, default='NURSE_FIRST')
    stage = models.CharField(max_length=20, choices=STAGE_CHOICES, default='TRIAGE')
    paper_file_number = models.CharField(max_length=40, blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.patient.full_name} @ {self.unit} ({self.stage})"


class TriageVitalsSlip(models.Model):
    visit = models.OneToOneField(FacilityVisit, on_delete=models.CASCADE, related_name='vitals')
    nurse_name = models.CharField(max_length=80)
    systolic_bp = models.PositiveIntegerField(help_text="mmHg")
    diastolic_bp = models.PositiveIntegerField(help_text="mmHg")
    pulse_rate = models.PositiveIntegerField(help_text="bpm")
    temperature_celsius = models.DecimalField(max_digits=4, decimal_places=1)
    weight_kg = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    respiratory_rate = models.PositiveIntegerField(default=18)
    paper_form_sheet_id = models.CharField(max_length=50, blank=True)
    observations = models.TextField(blank=True)
    recorded_at = models.DateTimeField(auto_now_add=True)

    def bp_reading(self):
        return f"{self.systolic_bp}/{self.diastolic_bp} mmHg"

    def is_feverish(self):
        return self.temperature_celsius >= 38.0

    def bp_warning(self):
        if self.systolic_bp >= 140 or self.diastolic_bp >= 90:
            return "Elevated BP"
        return "Normal Range"


class PaperInvestigationChit(models.Model):
    SERVICE_TARGET = [
        ('LAB', 'Laboratory Services'),
        ('SCAN', 'Radiology & Scan Department'),
    ]

    STATUS_CHOICES = [
        ('ORDERED', 'Paper Chit Issued'),
        ('PATIENT_EN_ROUTE', 'Patient Carrying Chit to Department'),
        ('SAMPLE_OR_SCAN_TAKEN', 'Procedure Performed / Specimen Taken'),
        ('RESULTS_READY', 'Results Printed for Physical Pickup'),
        ('DELIVERED_TO_DOCTOR', 'Results Carried Back to Doctor'),
    ]

    visit = models.ForeignKey(FacilityVisit, on_delete=models.CASCADE, related_name='chits')
    chit_number = models.CharField(max_length=40, unique=True)
    department = models.CharField(max_length=10, choices=SERVICE_TARGET, default='LAB')
    test_requested = models.CharField(max_length=120)
    ordered_by_role = models.CharField(max_length=30, default='Nurse')
    ordering_person = models.CharField(max_length=80)
    patient_carries_manually = models.BooleanField(default=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='ORDERED')
    external_transfer_facility = models.CharField(max_length=100, blank=True)
    technician_name = models.CharField(max_length=80, blank=True)
    findings_summary = models.TextField(blank=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.chit_number}: {self.test_requested} ({self.get_status_display()})"


class DoctorConsultation(models.Model):
    visit = models.OneToOneField(FacilityVisit, on_delete=models.CASCADE, related_name='doctor_review')
    doctor_name = models.CharField(max_length=90)
    clinical_history_summary = models.TextField(blank=True)
    working_diagnosis = models.CharField(max_length=200)
    treatment_plan = models.TextField()
    paper_prescription_written = models.TextField()
    handed_to_patient = models.BooleanField(default=True)
    consulted_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Dr. {self.doctor_name} -> {self.visit.patient.full_name}"


class DowntimePaperRecord(models.Model):
    UNIT_ORIGIN = [
        ('MATERNITY', 'Maternity Unit Log'),
        ('INPATIENT', 'General Inpatient Unit Log'),
        ('DOWNTIME_OPD', 'CMIS Network Downtime Form'),
    ]

    TARGET_MODULE = [
        ('CMIS_CORE', 'CMIS Core Electronic Modules'),
        ('SID_HMIS_MOH', 'Ministry of Health SID-HMIS Portal'),
    ]

    batch_reference = models.CharField(max_length=50)
    clerk_name = models.CharField(max_length=80)
    unit_origin = models.CharField(max_length=20, choices=UNIT_ORIGIN, default='DOWNTIME_OPD')
    target_module = models.CharField(max_length=20, choices=TARGET_MODULE, default='CMIS_CORE')
    patient_name_or_id = models.CharField(max_length=120)
    paper_details_summary = models.TextField()
    downtime_occurred_at = models.DateField(default=timezone.now)
    network_restored = models.BooleanField(default=False)
    entered_electronically = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Batch {self.batch_reference} [{self.unit_origin}]"


class PharmacyDispenseLog(models.Model):
    visit = models.ForeignKey(FacilityVisit, on_delete=models.CASCADE, related_name='pharmacy_dispenses')
    pharmacist_name = models.CharField(max_length=80, blank=True)
    prescription_verified_from_paper = models.BooleanField(default=True)
    dispensed_items = models.TextField()
    collected_by_patient = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)
