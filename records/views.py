from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from django.utils import timezone
from .models import (
    PatientRecord,
    FacilityVisit,
    TriageVitalsSlip,
    PaperInvestigationChit,
    DoctorConsultation,
    DowntimePaperRecord,
    PharmacyDispenseLog,
)
from .forms import (
    PatientSearchForm,
    PatientRecordForm,
    StartVisitForm,
    TriageVitalsForm,
    IssueChitForm,
    ResultEntryForm,
    DoctorConsultationForm,
    DowntimeLogForm,
)

def dashboard(request):
    search_form = PatientSearchForm(request.GET or None)
    search_query = request.GET.get('query', '').strip()
    search_results = []

    if search_query:
        search_results = PatientRecord.objects.filter(
            Q(cmis_number__icontains=search_query) |
            Q(national_id__icontains=search_query) |
            Q(full_name__icontains=search_query) |
            Q(cellphone__icontains=search_query)
        )[:10]

    active_visits = FacilityVisit.objects.exclude(stage='COMPLETED').order_by('-started_at')[:8]
    pending_chits = PaperInvestigationChit.objects.exclude(status='DELIVERED_TO_DOCTOR').order_by('-issued_at')[:6]
    downtime_backlog = DowntimePaperRecord.objects.filter(entered_electronically=False).count()

    total_patients = PatientRecord.objects.count()
    active_visit_count = FacilityVisit.objects.exclude(stage='COMPLETED').count()

    context = {
        'search_form': search_form,
        'search_query': search_query,
        'search_results': search_results,
        'active_visits': active_visits,
        'pending_chits': pending_chits,
        'downtime_backlog': downtime_backlog,
        'total_patients': total_patients,
        'active_visit_count': active_visit_count,
    }
    return render(request, 'records/dashboard.html', context)


def patient_registry(request):
    search_form = PatientSearchForm(request.GET or None)
    query = request.GET.get('query', '').strip()

    patients = PatientRecord.objects.all().order_by('-created_at')
    if query:
        patients = patients.filter(
            Q(cmis_number__icontains=query) |
            Q(national_id__icontains=query) |
            Q(full_name__icontains=query) |
            Q(cellphone__icontains=query)
        )

    context = {
        'patients': patients[:35],
        'search_form': search_form,
        'query': query,
    }
    return render(request, 'records/patient_registry.html', context)


def patient_create(request):
    if request.method == 'POST':
        form = PatientRecordForm(request.POST)
        if form.is_valid():
            patient = form.save()
            return redirect('patient_detail', pk=patient.pk)
    else:
        form = PatientRecordForm()

    return render(request, 'records/patient_form.html', {'form': form})


def patient_detail(request, pk):
    patient = get_object_or_404(PatientRecord, pk=pk)
    visits = patient.visits.all().order_by('-started_at')
    downtime_records = DowntimePaperRecord.objects.filter(patient_name_or_id__icontains=patient.cmis_number)

    return render(request, 'records/patient_detail.html', {
        'patient': patient,
        'visits': visits,
        'downtime_records': downtime_records,
    })


def start_visit(request, patient_id):
    patient = get_object_or_404(PatientRecord, pk=patient_id)
    if request.method == 'POST':
        form = StartVisitForm(request.POST)
        if form.is_valid():
            visit = form.save(commit=False)
            visit.patient = patient
            if visit.pathway == 'DOCTOR_FIRST':
                visit.stage = 'DOCTOR'
            else:
                visit.stage = 'TRIAGE'
            visit.save()
            return redirect('visit_detail', pk=visit.pk)
    else:
        initial_file = f"FL-{patient.id:04d}"
        form = StartVisitForm(initial={'paper_file_number': initial_file})

    return render(request, 'records/start_visit.html', {
        'form': form,
        'patient': patient,
    })


def visit_detail(request, pk):
    visit = get_object_or_404(FacilityVisit, pk=pk)
    vitals = getattr(visit, 'vitals', None)
    doctor_review = getattr(visit, 'doctor_review', None)
    chits = visit.chits.all().order_by('-issued_at')
    dispenses = visit.pharmacy_dispenses.all().order_by('-timestamp')

    return render(request, 'records/visit_detail.html', {
        'visit': visit,
        'vitals': vitals,
        'doctor_review': doctor_review,
        'chits': chits,
        'dispenses': dispenses,
    })


def record_vitals(request, visit_id):
    visit = get_object_or_404(FacilityVisit, pk=visit_id)
    existing_vitals = getattr(visit, 'vitals', None)

    if request.method == 'POST':
        form = TriageVitalsForm(request.POST, instance=existing_vitals)
        if form.is_valid():
            vitals = form.save(commit=False)
            vitals.visit = visit
            vitals.save()

            next_step = request.POST.get('next_action', 'investigation')
            if next_step == 'investigation':
                visit.stage = 'INVESTIGATIONS'
            else:
                visit.stage = 'DOCTOR'
            visit.save()

            return redirect('visit_detail', pk=visit.pk)
    else:
        form = TriageVitalsForm(instance=existing_vitals)

    return render(request, 'records/record_vitals.html', {
        'form': form,
        'visit': visit,
    })


def issue_investigation_chit(request, visit_id):
    visit = get_object_or_404(FacilityVisit, pk=visit_id)
    if request.method == 'POST':
        form = IssueChitForm(request.POST)
        if form.is_valid():
            chit = form.save(commit=False)
            chit.visit = visit
            chit.save()
            visit.stage = 'INVESTIGATIONS'
            visit.save()
            return redirect('visit_detail', pk=visit.pk)
    else:
        count = PaperInvestigationChit.objects.filter(visit=visit).count() + 1
        dept_prefix = "LAB"
        suggested_code = f"CHIT-{dept_prefix}-{visit.id}-{count}"
        role_guess = "Nurse" if visit.pathway == 'NURSE_FIRST' else "Medical Officer"
        form = IssueChitForm(initial={
            'chit_number': suggested_code,
            'ordered_by_role': role_guess,
            'patient_carries_manually': True,
        })

    return render(request, 'records/issue_chit.html', {
        'form': form,
        'visit': visit,
    })


def investigation_desk(request):
    dept_filter = request.GET.get('dept', '')
    chits = PaperInvestigationChit.objects.all().order_by('-issued_at')

    if dept_filter in ['LAB', 'SCAN']:
        chits = chits.filter(department=dept_filter)

    return render(request, 'records/investigation_desk.html', {
        'chits': chits,
        'active_filter': dept_filter,
    })


def update_chit(request, pk):
    chit = get_object_or_404(PaperInvestigationChit, pk=pk)
    if request.method == 'POST':
        form = ResultEntryForm(request.POST, instance=chit)
        if form.is_valid():
            saved_chit = form.save(commit=False)
            if saved_chit.status in ['RESULTS_READY', 'DELIVERED_TO_DOCTOR'] and not saved_chit.completed_at:
                saved_chit.completed_at = timezone.now()
            saved_chit.save()
            return redirect('investigation_desk')
    else:
        form = ResultEntryForm(instance=chit)

    return render(request, 'records/update_chit.html', {
        'form': form,
        'chit': chit,
    })


def doctor_consultation(request, visit_id):
    visit = get_object_or_404(FacilityVisit, pk=visit_id)
    existing_consult = getattr(visit, 'doctor_review', None)

    if request.method == 'POST':
        form = DoctorConsultationForm(request.POST, instance=existing_consult)
        if form.is_valid():
            consult = form.save(commit=False)
            consult.visit = visit
            consult.save()
            visit.stage = 'PHARMACY'
            visit.save()
            return redirect('visit_detail', pk=visit.pk)
    else:
        form = DoctorConsultationForm(instance=existing_consult)

    return render(request, 'records/doctor_consult.html', {
        'form': form,
        'visit': visit,
        'vitals': getattr(visit, 'vitals', None),
        'chits': visit.chits.all(),
    })


def pharmacy_queue(request):
    pending_visits = FacilityVisit.objects.filter(stage='PHARMACY').order_by('-started_at')

    if request.method == 'POST':
        visit_id = request.POST.get('visit_id')
        visit = get_object_or_404(FacilityVisit, pk=visit_id)
        pharmacist_name = request.POST.get('pharmacist_name', 'On-Duty Pharmacist').strip()
        dispense_notes = request.POST.get('dispense_notes', '').strip()

        consult = getattr(visit, 'doctor_review', None)
        meds_text = consult.paper_prescription_written if consult else 'Prescription from paper docket'

        PharmacyDispenseLog.objects.create(
            visit=visit,
            pharmacist_name=pharmacist_name,
            prescription_verified_from_paper=True,
            dispensed_items=meds_text,
            collected_by_patient=True,
            notes=dispense_notes,
        )

        visit.stage = 'COMPLETED'
        visit.closed_at = timezone.now()
        visit.save()

        return redirect('pharmacy_queue')

    dispensed_history = PharmacyDispenseLog.objects.all().order_by('-timestamp')[:10]

    return render(request, 'records/pharmacy_queue.html', {
        'pending_visits': pending_visits,
        'dispensed_history': dispensed_history,
    })


def data_clerk_portal(request):
    if request.method == 'POST' and 'sync_item' in request.POST:
        item_id = request.POST.get('item_id')
        item = get_object_or_404(DowntimePaperRecord, pk=item_id)
        item.network_restored = True
        item.entered_electronically = True
        item.processed_at = timezone.now()
        item.save()
        return redirect('data_clerk_portal')

    if request.method == 'POST' and 'create_batch' in request.POST:
        form = DowntimeLogForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('data_clerk_portal')
    else:
        form = DowntimeLogForm()

    pending_downtime = DowntimePaperRecord.objects.filter(entered_electronically=False).order_by('-downtime_occurred_at')
    synced_records = DowntimePaperRecord.objects.filter(entered_electronically=True).order_by('-processed_at')[:12]

    return render(request, 'records/data_clerk.html', {
        'form': form,
        'pending_downtime': pending_downtime,
        'synced_records': synced_records,
    })


def dfd_visualizer(request):
    return render(request, 'records/dfd_level2.html')
