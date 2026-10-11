from django.contrib import admin
from .models import (
    PatientRecord,
    FacilityVisit,
    TriageVitalsSlip,
    PaperInvestigationChit,
    DoctorConsultation,
    DowntimePaperRecord,
    PharmacyDispenseLog,
)

@admin.register(PatientRecord)
class PatientRecordAdmin(admin.ModelAdmin):
    list_display = ('cmis_number', 'full_name', 'national_id', 'cellphone', 'gender', 'created_at')
    search_fields = ('cmis_number', 'national_id', 'full_name', 'cellphone')

@admin.register(FacilityVisit)
class FacilityVisitAdmin(admin.ModelAdmin):
    list_display = ('patient', 'unit', 'pathway', 'stage', 'started_at')
    list_filter = ('unit', 'pathway', 'stage')

@admin.register(TriageVitalsSlip)
class TriageVitalsSlipAdmin(admin.ModelAdmin):
    list_display = ('visit', 'nurse_name', 'systolic_bp', 'diastolic_bp', 'temperature_celsius', 'recorded_at')

@admin.register(PaperInvestigationChit)
class PaperInvestigationChitAdmin(admin.ModelAdmin):
    list_display = ('chit_number', 'visit', 'department', 'test_requested', 'status', 'patient_carries_manually')
    list_filter = ('department', 'status')

@admin.register(DoctorConsultation)
class DoctorConsultationAdmin(admin.ModelAdmin):
    list_display = ('doctor_name', 'visit', 'working_diagnosis', 'consulted_at')

@admin.register(DowntimePaperRecord)
class DowntimePaperRecordAdmin(admin.ModelAdmin):
    list_display = ('batch_reference', 'clerk_name', 'unit_origin', 'target_module', 'network_restored', 'entered_electronically')
    list_filter = ('unit_origin', 'target_module', 'network_restored', 'entered_electronically')

@admin.register(PharmacyDispenseLog)
class PharmacyDispenseLogAdmin(admin.ModelAdmin):
    list_display = ('visit', 'pharmacist_name', 'collected_by_patient', 'timestamp')
