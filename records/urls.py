from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('patients/', views.patient_registry, name='patient_registry'),
    path('patients/new/', views.patient_create, name='patient_create'),
    path('patients/<int:pk>/', views.patient_detail, name='patient_detail'),
    path('patients/<int:patient_id>/start-visit/', views.start_visit, name='start_visit'),
    path('visits/<int:pk>/', views.visit_detail, name='visit_detail'),
    path('visits/<int:visit_id>/vitals/', views.record_vitals, name='record_vitals'),
    path('visits/<int:visit_id>/issue-chit/', views.issue_investigation_chit, name='issue_chit'),
    path('visits/<int:visit_id>/consultation/', views.doctor_consultation, name='doctor_consultation'),
    path('investigations/', views.investigation_desk, name='investigation_desk'),
    path('investigations/<int:pk>/update/', views.update_chit, name='update_chit'),
    path('pharmacy/', views.pharmacy_queue, name='pharmacy_queue'),
    path('data-clerk/', views.data_clerk_portal, name='data_clerk_portal'),
    path('dfd-level2/', views.dfd_visualizer, name='dfd_level2'),
]
