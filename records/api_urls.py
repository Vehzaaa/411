from rest_framework.routers import DefaultRouter
from .api_views import (
    PatientRecordViewSet,
    FacilityVisitViewSet,
    TriageVitalsSlipViewSet,
    PaperInvestigationChitViewSet,
    DoctorConsultationViewSet,
    PharmacyDispenseLogViewSet,
    DowntimePaperRecordViewSet,
)

router = DefaultRouter()
router.register(r'patients', PatientRecordViewSet, basename='api-patient')
router.register(r'visits', FacilityVisitViewSet, basename='api-visit')
router.register(r'vitals', TriageVitalsSlipViewSet, basename='api-vitals')
router.register(r'chits', PaperInvestigationChitViewSet, basename='api-chit')
router.register(r'consultations', DoctorConsultationViewSet, basename='api-consultation')
router.register(r'pharmacy', PharmacyDispenseLogViewSet, basename='api-pharmacy')
router.register(r'downtime-records', DowntimePaperRecordViewSet, basename='api-downtime')

urlpatterns = router.urls
