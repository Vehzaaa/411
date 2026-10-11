from django.test import TestCase
from .models import PatientRecord, FacilityVisit, TriageVitalsSlip

class PatientProcessTests(TestCase):
    def test_vitals_fever_and_bp_indicator(self):
        pat = PatientRecord.objects.create(
            cmis_number="CMIS-TEST-001",
            national_id="9901015100011",
            full_name="Themba Dlamini",
            cellphone="76123456"
        )
        visit = FacilityVisit.objects.create(
            patient=pat,
            unit="OPD",
            stage="TRIAGE"
        )
        slip = TriageVitalsSlip.objects.create(
            visit=visit,
            nurse_name="Sister N. Simelane",
            systolic_bp=145,
            diastolic_bp=95,
            pulse_rate=88,
            temperature_celsius=38.6
        )
        self.assertTrue(slip.is_feverish())
        self.assertEqual(slip.bp_warning(), "Elevated BP")
