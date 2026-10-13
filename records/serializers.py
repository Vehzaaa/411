from rest_framework import serializers
from .models import (
    PatientRecord,
    FacilityVisit,
    TriageVitalsSlip,
    PaperInvestigationChit,
    DoctorConsultation,
    DowntimePaperRecord,
    PharmacyDispenseLog,
)


class TriageVitalsSlipSerializer(serializers.ModelSerializer):
    bp_reading = serializers.CharField(read_only=True)
    is_feverish = serializers.BooleanField(read_only=True)
    bp_warning = serializers.CharField(read_only=True)

    class Meta:
        model = TriageVitalsSlip
        fields = '__all__'


class PaperInvestigationChitSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaperInvestigationChit
        fields = '__all__'


class DoctorConsultationSerializer(serializers.ModelSerializer):
    class Meta:
        model = DoctorConsultation
        fields = '__all__'


class PharmacyDispenseLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = PharmacyDispenseLog
        fields = '__all__'


class FacilityVisitSerializer(serializers.ModelSerializer):
    vitals = TriageVitalsSlipSerializer(read_only=True)
    doctor_review = DoctorConsultationSerializer(read_only=True)
    chits = PaperInvestigationChitSerializer(many=True, read_only=True)
    pharmacy_dispenses = PharmacyDispenseLogSerializer(many=True, read_only=True)

    class Meta:
        model = FacilityVisit
        fields = '__all__'


class PatientRecordSerializer(serializers.ModelSerializer):
    visits = FacilityVisitSerializer(many=True, read_only=True)

    class Meta:
        model = PatientRecord
        fields = '__all__'


class DowntimePaperRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = DowntimePaperRecord
        fields = '__all__'
