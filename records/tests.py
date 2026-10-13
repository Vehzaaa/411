from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase
from .models import (
    PatientRecord,
    FacilityVisit,
    TriageVitalsSlip,
    PaperInvestigationChit,
    DowntimePaperRecord,
)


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


class RecordsAPITests(APITestCase):
    def test_patient_crud_and_search(self):
        post_response = self.client.post('/api/patients/', {
            'cmis_number': 'CMIS-API-100',
            'national_id': '8801015100022',
            'full_name': 'Sipho Zulu',
            'cellphone': '76554433',
            'gender': 'M',
        }, format='json')
        self.assertEqual(post_response.status_code, status.HTTP_201_CREATED)
        patient_id = post_response.data['id']

        list_response = self.client.get('/api/patients/?search=Sipho')
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(list_response.data[0]['cmis_number'], 'CMIS-API-100')

        visit_response = self.client.post(f'/api/patients/{patient_id}/start-visit/', {
            'unit': 'OPD',
            'pathway': 'NURSE_FIRST',
        }, format='json')
        self.assertEqual(visit_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(visit_response.data['stage'], 'TRIAGE')
        visit_id = visit_response.data['id']

        vitals_response = self.client.post(f'/api/visits/{visit_id}/vitals/', {
            'nurse_name': 'Sister M. Shongwe',
            'systolic_bp': 120,
            'diastolic_bp': 80,
            'pulse_rate': 72,
            'temperature_celsius': '36.8',
            'respiratory_rate': 18,
            'next_action': 'investigation',
        }, format='json')
        self.assertEqual(vitals_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(vitals_response.data['bp_warning'], 'Normal Range')

        chit_response = self.client.post(f'/api/visits/{visit_id}/issue-chit/', {
            'department': 'LAB',
            'test_requested': 'Full Blood Count',
            'ordering_person': 'Sister M. Shongwe',
            'ordered_by_role': 'Nurse',
        }, format='json')
        self.assertEqual(chit_response.status_code, status.HTTP_201_CREATED)
        chit_id = chit_response.data['id']

        chit_update_response = self.client.post(f'/api/chits/{chit_id}/update-status/', {
            'status': 'RESULTS_READY',
            'technician_name': 'Lab Tech Khumalo',
            'findings_summary': 'Normal range for all parameters',
        }, format='json')
        self.assertEqual(chit_update_response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(chit_update_response.data['completed_at'])

        consult_response = self.client.post(f'/api/visits/{visit_id}/consultation/', {
            'doctor_name': 'Dr. Nxumalo',
            'working_diagnosis': 'Mild viral syndrome',
            'treatment_plan': 'Rest and hydration',
            'paper_prescription_written': 'Paracetamol 500mg TDS x 3 days',
        }, format='json')
        self.assertEqual(consult_response.status_code, status.HTTP_201_CREATED)

        visit_check = self.client.get(f'/api/visits/{visit_id}/')
        self.assertEqual(visit_check.data['stage'], 'PHARMACY')

        dispense_response = self.client.post(f'/api/visits/{visit_id}/dispense/', {
            'pharmacist_name': 'Pharm. Dlamini',
            'notes': 'Dispensed as prescribed',
        }, format='json')
        self.assertEqual(dispense_response.status_code, status.HTTP_201_CREATED)

        completed_visit = self.client.get(f'/api/visits/{visit_id}/')
        self.assertEqual(completed_visit.data['stage'], 'COMPLETED')
        self.assertIsNotNone(completed_visit.data['closed_at'])

    def test_downtime_sync_endpoint(self):
        record = DowntimePaperRecord.objects.create(
            batch_reference='BATCH-2026-01',
            clerk_name='Clerk Masuku',
            unit_origin='DOWNTIME_OPD',
            target_module='CMIS_CORE',
            patient_name_or_id='CMIS-OFFLINE-99',
            paper_details_summary='Emergency paper entry',
        )
        sync_response = self.client.post(f'/api/downtime-records/{record.id}/sync/')
        self.assertEqual(sync_response.status_code, status.HTTP_200_OK)
        self.assertTrue(sync_response.data['entered_electronically'])
        self.assertTrue(sync_response.data['network_restored'])
