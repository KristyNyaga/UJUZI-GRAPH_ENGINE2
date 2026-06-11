from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import RegisterForm, RenameResumeForm, ResumeScanForm
from .models import EscoOccupation, JobSeeker, Resume
from cv_pipeline.career_handoff import matching_uris_from_profile
from cv_pipeline.services import run_cv_pipeline

from .nlp_service import extract_text_from_upload
from .services import (
    calculate_learning_paths,
    evaluate_specific_job,
    process_and_save_resume,
    rank_jobs_and_find_gaps,
)
from .utils import (
    enrich_learning_paths,
    enrich_missing_skills,
    get_user_resume,
    job_seeker_required,
)

def register(request):
    if request.user.is_authenticated:
        return redirect('recommender:dashboard')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            JobSeeker.objects.create(
                auth_user=user,
                email=form.cleaned_data['email'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
            )
            login(request, user)
            messages.success(request, 'Welcome! Your account has been created.')
            return redirect('recommender:dashboard')
    else:
        form = RegisterForm()

    return render(request, 'recommender/register.html', {'form': form})


@login_required
@job_seeker_required
def dashboard(request):
    job_seeker = request.job_seeker

    last_resume = (
        job_seeker.resumes
        .exclude(scanned_at__isnull=True)
        .order_by('-scanned_at')
        .first()
    )
    resume_count = job_seeker.resumes.count()
    scan_form = ResumeScanForm()

    return render(request, 'recommender/dashboard.html', {
        'job_seeker': job_seeker,
        'last_resume': last_resume,
        'resume_count': resume_count,
        'scan_form': scan_form,
    })


@login_required
@job_seeker_required
@require_POST
def scan_resume(request):
    job_seeker = request.job_seeker
    form = ResumeScanForm(request.POST, request.FILES)

    if not form.is_valid():
        for error in form.non_field_errors():
            messages.error(request, error)
        return redirect('recommender:dashboard')

    cv_text = form.cleaned_data.get('cv_text', '').strip()
    resume_file = form.cleaned_data.get('resume_file')

    if resume_file and not cv_text:
        extracted = extract_text_from_upload(resume_file)
        if extracted is None:
            messages.warning(
                request,
                'PDF/DOCX parsing is not yet supported. Please paste your CV text instead.',
            )
            return redirect('recommender:dashboard')
        cv_text = extracted.strip()

    if len(cv_text) < 20:
        messages.error(request, 'CV text is too short. Please paste more content.')
        return redirect('recommender:dashboard')

    try:
        pipeline_result = run_cv_pipeline(cv_text)
    except Exception as exc:
        messages.error(request, f'CV pipeline failed: {exc}')
        return redirect('recommender:dashboard')

    layer_4_profile = pipeline_result.layer_4_profile
    # Her pipeline: explicit URIs only (skills_for_matching). Full list → extraction_snapshot.
    matching_uris = matching_uris_from_profile(layer_4_profile)
    if not matching_uris:
        messages.error(
            request,
            'Skills were extracted but none linked to ESCO URIs. '
            'Try a more technical CV or check the skills dictionary.',
        )
        return redirect('recommender:dashboard')

    profile_title = form.cleaned_data.get('profile_title') or (
        f"Resume Scan {timezone.now().strftime('%b %d, %Y %H:%M')}"
    )

    resume = Resume.objects.create(
        user=job_seeker,
        profile_title=profile_title,
    )

    result = process_and_save_resume(resume.resume_id, matching_uris)
    if result.get('error'):
        resume.delete()
        messages.error(request, result['error'])
        return redirect('recommender:dashboard')

    resume.scanned_at = timezone.now()
    resume.explicit_skill_count = result['explicit_count']
    resume.inferred_skill_count = result['inferred_skills_added']
    resume.cv_snippet = cv_text[:300]
    resume.pipeline_id = pipeline_result.pipeline_id
    resume.extraction_snapshot = layer_4_profile
    resume.save()

    request.session['active_resume_id'] = str(resume.resume_id)
    messages.success(
        request,
        f'Profile saved with {result["explicit_count"]} explicit and '
        f'{result["inferred_skills_added"]} inferred skills.',
    )
    return redirect('recommender:skills_result', resume_id=resume.resume_id)


@login_required
@job_seeker_required
def skills_result(request, resume_id):
    job_seeker = request.job_seeker
    resume = get_user_resume(job_seeker, resume_id, request)

    explicit_skills = []
    implicit_skills = []
    for rs in resume.skills.select_related('skill').all():
        entry = {
            'label': rs.skill.preferred_label,
            'uri': rs.skill.skill_uri,
        }
        if rs.acquisition_source == 'Explicit (NLP)':
            explicit_skills.append(entry)
        else:
            implicit_skills.append(entry)

    explicit_skills.sort(key=lambda s: s['label'])
    implicit_skills.sort(key=lambda s: s['label'])

    return render(request, 'recommender/skills_result.html', {
        'resume': resume,
        'explicit_skills': explicit_skills,
        'implicit_skills': implicit_skills,
    })


@login_required
@job_seeker_required
def explore_jobs(request, resume_id):
    job_seeker = request.job_seeker
    resume = get_user_resume(job_seeker, resume_id, request)

    raw_jobs = rank_jobs_and_find_gaps(resume.resume_id, top_n=5)
    if isinstance(raw_jobs, dict) and raw_jobs.get('error'):
        messages.error(request, raw_jobs['error'])
        return redirect('recommender:skills_result', resume_id=resume.resume_id)

    jobs = [enrich_missing_skills(job) for job in raw_jobs]

    return render(request, 'recommender/explore_jobs.html', {
        'resume': resume,
        'jobs': jobs,
    })


@login_required
@job_seeker_required
def discover_jobs(request, resume_id):
    job_seeker = request.job_seeker
    resume = get_user_resume(job_seeker, resume_id, request)

    available_jobs = EscoOccupation.objects.order_by('job_title')

    selected_job_uri = request.GET.get('job')
    evaluation = None
    learning_paths = []

    if selected_job_uri:
        raw_eval = evaluate_specific_job(resume.resume_id, selected_job_uri)
        if isinstance(raw_eval, dict) and raw_eval.get('error'):
            messages.error(request, raw_eval['error'])
        else:
            evaluation = enrich_missing_skills(raw_eval)
            raw_paths = calculate_learning_paths(
                raw_eval['user_skill_uris'],
                raw_eval['missing_skill_uris'],
            )
            if isinstance(raw_paths, dict) and raw_paths.get('error'):
                messages.error(request, raw_paths['error'])
            else:
                learning_paths = enrich_learning_paths(raw_paths)

    return render(request, 'recommender/discover_jobs.html', {
        'resume': resume,
        'available_jobs': available_jobs,
        'selected_job_uri': selected_job_uri,
        'evaluation': evaluation,
        'learning_paths': learning_paths,
    })


@login_required
@job_seeker_required
def resume_manager(request):
    job_seeker = request.job_seeker
    resumes = job_seeker.resumes.order_by('-scanned_at', '-profile_title')

    return render(request, 'recommender/resume_manager.html', {
        'resumes': resumes,
    })


@login_required
@job_seeker_required
@require_POST
def rename_resume(request, resume_id):
    job_seeker = request.job_seeker
    resume = get_user_resume(job_seeker, resume_id, request)
    form = RenameResumeForm(request.POST)

    if form.is_valid():
        resume.profile_title = form.cleaned_data['profile_title']
        resume.save()
        messages.success(request, 'Profile renamed successfully.')
    else:
        messages.error(request, 'Invalid profile name.')

    return redirect('recommender:resume_manager')


@login_required
@job_seeker_required
@require_POST
def delete_resume(request, resume_id):
    job_seeker = request.job_seeker
    resume = get_user_resume(job_seeker, resume_id, request)
    title = resume.profile_title
    resume.delete()
    messages.success(request, f'"{title}" has been deleted.')
    return redirect('recommender:resume_manager')
