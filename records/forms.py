from django import forms
from .models import (
    PatientRecord,
    FacilityVisit,
    TriageVitalsSlip,
    PaperInvestigationChit,
    DoctorConsultation,
    DowntimePaperRecord,
)

class PatientSearchForm(forms.Form):
    query = forms.CharField(
        required=False,
        label="Search CMIS",
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter Patient ID, National ID, Phone or Name...',
            'class': 'form-input student-search'
        })
    )

class PatientRecordForm(forms.ModelForm):
    class Meta:
        model = PatientRecord
        fields = ['cmis_number', 'national_id', 'full_name', 'cellphone', 'gender', 'date_of_birth', 'residential_area']
        widgets = {
            'cmis_number': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. CMIS-2026-904'}),
            'national_id': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '13-digit National ID'}),
            'full_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Full Legal Name'}),
            'cellphone': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '+268 76... / 78...'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-input', 'type': 'date'}),
            'residential_area': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Msunduza, Mbabane'}),
        }

class StartVisitForm(forms.ModelForm):
    class Meta:
        model = FacilityVisit
        fields = ['unit', 'pathway', 'paper_file_number']
        widgets = {
            'unit': forms.Select(attrs={'class': 'form-select'}),
            'pathway': forms.Select(attrs={'class': 'form-select'}),
            'paper_file_number': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Folder / Physical Card No.'}),
        }

class TriageVitalsForm(forms.ModelForm):
    class Meta:
        model = TriageVitalsSlip
        fields = [
            'nurse_name',
            'systolic_bp',
            'diastolic_bp',
            'pulse_rate',
            'temperature_celsius',
            'weight_kg',
            'respiratory_rate',
            'paper_form_sheet_id',
            'observations'
        ]
        widgets = {
            'nurse_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Nurse on Duty'}),
            'systolic_bp': forms.NumberInput(attrs={'class': 'form-input-short', 'placeholder': '120'}),
            'diastolic_bp': forms.NumberInput(attrs={'class': 'form-input-short', 'placeholder': '80'}),
            'pulse_rate': forms.NumberInput(attrs={'class': 'form-input-short', 'placeholder': '72'}),
            'temperature_celsius': forms.NumberInput(attrs={'class': 'form-input-short', 'step': '0.1', 'placeholder': '36.8'}),
            'weight_kg': forms.NumberInput(attrs={'class': 'form-input-short', 'step': '0.1', 'placeholder': '65.0'}),
            'respiratory_rate': forms.NumberInput(attrs={'class': 'form-input-short', 'placeholder': '18'}),
            'paper_form_sheet_id': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Vitals Paper Form Sheet Serial'}),
            'observations': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3, 'placeholder': 'Patient complaints, visible distress, notes...'}),
        }

class IssueChitForm(forms.ModelForm):
    class Meta:
        model = PaperInvestigationChit
        fields = [
            'chit_number',
            'department',
            'test_requested',
            'ordered_by_role',
            'ordering_person',
            'patient_carries_manually',
            'external_transfer_facility'
        ]
        widgets = {
            'chit_number': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. CHIT-LAB-042'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'test_requested': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Full Blood Count / Chest X-Ray'}),
            'ordered_by_role': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Nurse / Medical Officer'}),
            'ordering_person': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Staff Member Name'}),
            'patient_carries_manually': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
            'external_transfer_facility': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Leave blank if internal'}),
        }

class ResultEntryForm(forms.ModelForm):
    class Meta:
        model = PaperInvestigationChit
        fields = ['status', 'technician_name', 'findings_summary']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
            'technician_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Technician Name'}),
            'findings_summary': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 4, 'placeholder': 'Record lab values, scan impressions, or paper slip copy...'}),
        }

class DoctorConsultationForm(forms.ModelForm):
    class Meta:
        model = DoctorConsultation
        fields = [
            'doctor_name',
            'clinical_history_summary',
            'working_diagnosis',
            'treatment_plan',
            'paper_prescription_written',
            'handed_to_patient'
        ]
        widgets = {
            'doctor_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Dr. Initials / Name'}),
            'clinical_history_summary': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3, 'placeholder': 'Review of vitals, lab reports and verbal history...'}),
            'working_diagnosis': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Primary diagnosis'}),
            'treatment_plan': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3, 'placeholder': 'Plan and follow-up directives'}),
            'paper_prescription_written': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 4, 'placeholder': 'Prescription written on paper for patient to carry to pharmacy...'}),
            'handed_to_patient': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }

class DowntimeLogForm(forms.ModelForm):
    class Meta:
        model = DowntimePaperRecord
        fields = [
            'batch_reference',
            'clerk_name',
            'unit_origin',
            'target_module',
            'patient_name_or_id',
            'paper_details_summary',
            'network_restored'
        ]
        widgets = {
            'batch_reference': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'BATCH-DWN-09'}),
            'clerk_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Data Clerk Name'}),
            'unit_origin': forms.Select(attrs={'class': 'form-select'}),
            'target_module': forms.Select(attrs={'class': 'form-select'}),
            'patient_name_or_id': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Patient identifier from paper'}),
            'paper_details_summary': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3, 'placeholder': 'Summary of entries to synchronize...'}),
            'network_restored': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }
