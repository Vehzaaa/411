from django.db.models import Q
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import (
    PatientRecord,
    FacilityVisit,
    TriageVitalsSlip,
    PaperInvestigationChit,
    DoctorConsultation,
    DowntimePaperRecord,
    PharmacyDispenseLog,
)
from .serializers import (
    PatientRecordSerializer,
    FacilityVisitSerializer,
    TriageVitalsSlipSerializer,
    PaperInvestigationChitSerializer,
    DoctorConsultationSerializer,
    DowntimePaperRecordSerializer,
    PharmacyDispenseLogSerializer,
)


class PatientRecordViewSet(viewsets.ModelViewSet):
    queryset = PatientRecord.objects.all().order_by('-created_at')
    serializer_class = PatientRecordSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        query = self.request.query_params.get('search') or self.request.query_params.get('query')
        if query:
            query = query.strip()
            queryset = queryset.filter(
                Q(cmis_number__icontains=query) |
                Q(national_id__icontains=query) |
                Q(full_name__icontains=query) |
                Q(cellphone__icontains=query)
            )
        return queryset

    @action(detail=True, methods=['post'], url_path='start-visit')
    def start_visit(self, request, pk=None):
        patient = self.get_object()
        pathway = request.data.get('pathway', 'NURSE_FIRST')
        unit = request.data.get('unit', 'OPD')
        facility_name = request.data.get('facility_name', 'Mbabane Government Hospital')
        paper_file_number = request.data.get('paper_file_number', f"FL-{patient.id:04d}")

        stage = 'DOCTOR' if pathway == 'DOCTOR_FIRST' else 'TRIAGE'

        visit = FacilityVisit.objects.create(
            patient=patient,
            facility_name=facility_name,
            unit=unit,
            pathway=pathway,
            stage=stage,
            paper_file_number=paper_file_number,
        )
        serializer = FacilityVisitSerializer(visit, context={'request': request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class FacilityVisitViewSet(viewsets.ModelViewSet):
    queryset = FacilityVisit.objects.all().order_by('-started_at')
    serializer_class = FacilityVisitSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        stage = self.request.query_params.get('stage')
        unit = self.request.query_params.get('unit')
        pathway = self.request.query_params.get('pathway')
        patient_id = self.request.query_params.get('patient')

        if stage:
            queryset = queryset.filter(stage=stage)
        if unit:
            queryset = queryset.filter(unit=unit)
        if pathway:
            queryset = queryset.filter(pathway=pathway)
        if patient_id:
            queryset = queryset.filter(patient_id=patient_id)
        return queryset

    @action(detail=True, methods=['post'], url_path='vitals')
    def record_vitals(self, request, pk=None):
        visit = self.get_object()
        existing_vitals = getattr(visit, 'vitals', None)

        serializer = TriageVitalsSlipSerializer(
            instance=existing_vitals,
            data=dict(request.data, visit=visit.id),
            partial=bool(existing_vitals),
        )
        if serializer.is_valid():
            vitals = serializer.save(visit=visit)
            next_action = request.data.get('next_action', 'investigation')
            if next_action == 'investigation':
                visit.stage = 'INVESTIGATIONS'
            else:
                visit.stage = 'DOCTOR'
            visit.save()
            return Response(TriageVitalsSlipSerializer(vitals).data, status=status.HTTP_200_OK if existing_vitals else status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='issue-chit')
    def issue_chit(self, request, pk=None):
        visit = self.get_object()
        data = dict(request.data, visit=visit.id)
        if 'chit_number' not in data:
            count = PaperInvestigationChit.objects.filter(visit=visit).count() + 1
            dept = data.get('department', 'LAB')
            data['chit_number'] = f"CHIT-{dept}-{visit.id}-{count}"

        serializer = PaperInvestigationChitSerializer(data=data)
        if serializer.is_valid():
            chit = serializer.save(visit=visit)
            visit.stage = 'INVESTIGATIONS'
            visit.save()
            return Response(PaperInvestigationChitSerializer(chit).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='consultation')
    def record_consultation(self, request, pk=None):
        visit = self.get_object()
        existing_consult = getattr(visit, 'doctor_review', None)

        serializer = DoctorConsultationSerializer(
            instance=existing_consult,
            data=dict(request.data, visit=visit.id),
            partial=bool(existing_consult),
        )
        if serializer.is_valid():
            consult = serializer.save(visit=visit)
            visit.stage = 'PHARMACY'
            visit.save()
            return Response(DoctorConsultationSerializer(consult).data, status=status.HTTP_200_OK if existing_consult else status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='dispense')
    def dispense_pharmacy(self, request, pk=None):
        visit = self.get_object()
        pharmacist_name = request.data.get('pharmacist_name', 'On-Duty Pharmacist')
        dispense_notes = request.data.get('notes', '')
        dispensed_items = request.data.get('dispensed_items')

        if not dispensed_items:
            consult = getattr(visit, 'doctor_review', None)
            dispensed_items = consult.paper_prescription_written if consult else 'Prescription from paper docket'

        dispense = PharmacyDispenseLog.objects.create(
            visit=visit,
            pharmacist_name=pharmacist_name,
            prescription_verified_from_paper=True,
            dispensed_items=dispensed_items,
            collected_by_patient=True,
            notes=dispense_notes,
        )

        visit.stage = 'COMPLETED'
        visit.closed_at = timezone.now()
        visit.save()

        return Response(PharmacyDispenseLogSerializer(dispense).data, status=status.HTTP_201_CREATED)


class TriageVitalsSlipViewSet(viewsets.ModelViewSet):
    queryset = TriageVitalsSlip.objects.all().order_by('-recorded_at')
    serializer_class = TriageVitalsSlipSerializer


class PaperInvestigationChitViewSet(viewsets.ModelViewSet):
    queryset = PaperInvestigationChit.objects.all().order_by('-issued_at')
    serializer_class = PaperInvestigationChitSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        dept = self.request.query_params.get('department')
        status_param = self.request.query_params.get('status')
        visit_id = self.request.query_params.get('visit')

        if dept:
            queryset = queryset.filter(department=dept)
        if status_param:
            queryset = queryset.filter(status=status_param)
        if visit_id:
            queryset = queryset.filter(visit_id=visit_id)
        return queryset

    @action(detail=True, methods=['post'], url_path='update-status')
    def update_status(self, request, pk=None):
        chit = self.get_object()
        new_status = request.data.get('status', chit.status)
        chit.status = new_status

        if 'technician_name' in request.data:
            chit.technician_name = request.data['technician_name']
        if 'findings_summary' in request.data:
            chit.findings_summary = request.data['findings_summary']

        if new_status in ['RESULTS_READY', 'DELIVERED_TO_DOCTOR'] and not chit.completed_at:
            chit.completed_at = timezone.now()

        chit.save()
        return Response(PaperInvestigationChitSerializer(chit).data, status=status.HTTP_200_OK)


class DoctorConsultationViewSet(viewsets.ModelViewSet):
    queryset = DoctorConsultation.objects.all().order_by('-consulted_at')
    serializer_class = DoctorConsultationSerializer


class PharmacyDispenseLogViewSet(viewsets.ModelViewSet):
    queryset = PharmacyDispenseLog.objects.all().order_by('-timestamp')
    serializer_class = PharmacyDispenseLogSerializer


class DowntimePaperRecordViewSet(viewsets.ModelViewSet):
    queryset = DowntimePaperRecord.objects.all().order_by('-downtime_occurred_at')
    serializer_class = DowntimePaperRecordSerializer

    def get_queryset(self):
        queryset = super().get_queryset()
        synced = self.request.query_params.get('entered_electronically')
        if synced is not None:
            is_synced = synced.lower() in ['true', '1']
            queryset = queryset.filter(entered_electronically=is_synced)
        return queryset

    @action(detail=True, methods=['post'], url_path='sync')
    def sync_record(self, request, pk=None):
        record = self.get_object()
        record.network_restored = True
        record.entered_electronically = True
        record.processed_at = timezone.now()
        record.save()
        return Response(DowntimePaperRecordSerializer(record).data, status=status.HTTP_200_OK)
