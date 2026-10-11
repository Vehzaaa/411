import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='DowntimePaperRecord',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('batch_reference', models.CharField(max_length=50)),
                ('clerk_name', models.CharField(max_length=80)),
                ('unit_origin', models.CharField(choices=[('MATERNITY', 'Maternity Unit Log'), ('INPATIENT', 'General Inpatient Unit Log'), ('DOWNTIME_OPD', 'CMIS Network Downtime Form')], default='DOWNTIME_OPD', max_length=20)),
                ('target_module', models.CharField(choices=[('CMIS_CORE', 'CMIS Core Electronic Modules'), ('SID_HMIS_MOH', 'Ministry of Health SID-HMIS Portal')], default='CMIS_CORE', max_length=20)),
                ('patient_name_or_id', models.CharField(max_length=120)),
                ('paper_details_summary', models.TextField()),
                ('downtime_occurred_at', models.DateField(default=django.utils.timezone.now)),
                ('network_restored', models.BooleanField(default=False)),
                ('entered_electronically', models.BooleanField(default=False)),
                ('processed_at', models.DateTimeField(blank=True, null=True)),
            ],
        ),
        migrations.CreateModel(
            name='FacilityVisit',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('facility_name', models.CharField(default='Mbabane Government Hospital', max_length=120)),
                ('unit', models.CharField(choices=[('OPD', 'Outpatient Department'), ('MATERNITY', 'Maternity Unit'), ('INPATIENT', 'General Inpatient Unit'), ('EMERGENCY', 'Casualty / Emergency')], default='OPD', max_length=20)),
                ('pathway', models.CharField(choices=[('NURSE_FIRST', 'Nurse Assessment & Triage First'), ('DOCTOR_FIRST', 'Direct Doctor Triage')], default='NURSE_FIRST', max_length=20)),
                ('stage', models.CharField(choices=[('RECEPTION', 'Reception & CMIS Registry Search'), ('TRIAGE', 'Nurse Triage & Paper Vitals'), ('INVESTIGATIONS', 'Investigations (Lab & Radiology)'), ('DOCTOR', 'Doctor Consultation & Diagnosis'), ('PHARMACY', 'Pharmacy Dispensing Queue'), ('COMPLETED', 'Visit Completed / Patient Retained File')], default='TRIAGE', max_length=20)),
                ('paper_file_number', models.CharField(blank=True, max_length=40)),
                ('started_at', models.DateTimeField(auto_now_add=True)),
                ('closed_at', models.DateTimeField(blank=True, null=True)),
            ],
        ),
        migrations.CreateModel(
            name='PatientRecord',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('cmis_number', models.CharField(max_length=32, unique=True)),
                ('national_id', models.CharField(db_index=True, max_length=20)),
                ('full_name', models.CharField(max_length=120)),
                ('cellphone', models.CharField(max_length=25)),
                ('gender', models.CharField(choices=[('F', 'Female'), ('M', 'Male'), ('O', 'Other')], default='F', max_length=1)),
                ('date_of_birth', models.DateField(blank=True, null=True)),
                ('residential_area', models.CharField(blank=True, max_length=100)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name='DoctorConsultation',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('doctor_name', models.CharField(max_length=90)),
                ('clinical_history_summary', models.TextField(blank=True)),
                ('working_diagnosis', models.CharField(max_length=200)),
                ('treatment_plan', models.TextField()),
                ('paper_prescription_written', models.TextField()),
                ('handed_to_patient', models.BooleanField(default=True)),
                ('consulted_at', models.DateTimeField(auto_now_add=True)),
                ('visit', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='doctor_review', to='records.facilityvisit')),
            ],
        ),
        migrations.CreateModel(
            name='PaperInvestigationChit',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('chit_number', models.CharField(max_length=40, unique=True)),
                ('department', models.CharField(choices=[('LAB', 'Laboratory Services'), ('SCAN', 'Radiology & Scan Department')], default='LAB', max_length=10)),
                ('test_requested', models.CharField(max_length=120)),
                ('ordered_by_role', models.CharField(default='Nurse', max_length=30)),
                ('ordering_person', models.CharField(max_length=80)),
                ('patient_carries_manually', models.BooleanField(default=True)),
                ('status', models.CharField(choices=[('ORDERED', 'Paper Chit Issued'), ('PATIENT_EN_ROUTE', 'Patient Carrying Chit to Department'), ('SAMPLE_OR_SCAN_TAKEN', 'Procedure Performed / Specimen Taken'), ('RESULTS_READY', 'Results Printed for Physical Pickup'), ('DELIVERED_TO_DOCTOR', 'Results Carried Back to Doctor')], default='ORDERED', max_length=30)),
                ('external_transfer_facility', models.CharField(blank=True, max_length=100)),
                ('technician_name', models.CharField(blank=True, max_length=80)),
                ('findings_summary', models.TextField(blank=True)),
                ('issued_at', models.DateTimeField(auto_now_add=True)),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('visit', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='chits', to='records.facilityvisit')),
            ],
        ),
        migrations.AddField(
            model_name='facilityvisit',
            name='patient',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='visits', to='records.patientrecord'),
        ),
        migrations.CreateModel(
            name='PharmacyDispenseLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('pharmacist_name', models.CharField(blank=True, max_length=80)),
                ('prescription_verified_from_paper', models.BooleanField(default=True)),
                ('dispensed_items', models.TextField()),
                ('collected_by_patient', models.BooleanField(default=False)),
                ('timestamp', models.DateTimeField(auto_now_add=True)),
                ('notes', models.TextField(blank=True)),
                ('visit', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='pharmacy_dispenses', to='records.facilityvisit')),
            ],
        ),
        migrations.CreateModel(
            name='TriageVitalsSlip',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nurse_name', models.CharField(max_length=80)),
                ('systolic_bp', models.PositiveIntegerField(help_text='mmHg')),
                ('diastolic_bp', models.PositiveIntegerField(help_text='mmHg')),
                ('pulse_rate', models.PositiveIntegerField(help_text='bpm')),
                ('temperature_celsius', models.DecimalField(decimal_places=1, max_digits=4)),
                ('weight_kg', models.DecimalField(blank=True, decimal_places=1, max_digits=5, null=True)),
                ('respiratory_rate', models.PositiveIntegerField(default=18)),
                ('paper_form_sheet_id', models.CharField(blank=True, max_length=50)),
                ('observations', models.TextField(blank=True)),
                ('recorded_at', models.DateTimeField(auto_now_add=True)),
                ('visit', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='vitals', to='records.facilityvisit')),
            ],
        ),
    ]
