from functools import wraps

from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect

from .models import EscoSkill, JobSeeker, Resume

PIPELINE_USER_EMAIL = "pipeline@ujuzi.local"


def get_job_seeker(user):
    if not user.is_authenticated:
        return None
    try:
        return user.job_seeker
    except JobSeeker.DoesNotExist:
        return None


def job_seeker_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        job_seeker = get_job_seeker(request.user)
        if not job_seeker:
            messages.error(request, 'Profile not found. Please sign out and register again.')
            return redirect('recommender:logout')
        request.job_seeker = job_seeker
        return view_func(request, *args, **kwargs)
    return wrapper


def get_user_resume(job_seeker, resume_id, request=None):
    """Resume owned by this job seeker, or a pipeline handoff resume transferred on first access."""
    try:
        return Resume.objects.get(resume_id=resume_id, user=job_seeker)
    except Resume.DoesNotExist:
        pass

    session_id = request.session.get("career_resume_id") if request else None
    session_ok = session_id and str(session_id) == str(resume_id)

    try:
        resume = Resume.objects.get(
            resume_id=resume_id,
            user__email=PIPELINE_USER_EMAIL,
        )
    except Resume.DoesNotExist:
        raise Http404("No Resume matches the given query.") from None

    # Claim when this browser started the handoff, or any logged-in user opens the explore link.
    if session_ok or job_seeker is not None:
        resume.user = job_seeker
        resume.save(update_fields=["user"])
        if request:
            request.session.pop("career_resume_id", None)
        return resume

    raise Http404("No Resume matches the given query.")


def uri_labels(skill_uris):
    if not skill_uris:
        return {}
    skills = EscoSkill.objects.filter(skill_uri__in=skill_uris)
    return {s.skill_uri: s.preferred_label for s in skills}


def enrich_missing_skills(job_data):
    labels = uri_labels(job_data.get('missing_skill_uris', []))
    job_data['missing_skills'] = [
        {'uri': uri, 'label': labels.get(uri, uri.split('/')[-1])}
        for uri in job_data.get('missing_skill_uris', [])
    ]
    return job_data


def enrich_learning_paths(paths):
    all_uris = set()
    for path in paths:
        all_uris.add(path['target_gap_uri'])
        all_uris.update(path.get('optimal_path_uris', []))

    labels = uri_labels(all_uris)
    enriched = []
    for path in paths:
        target_uri = path['target_gap_uri']
        stepping_stones = [
            {
                'uri': uri,
                'label': labels.get(uri, uri.split('/')[-1]),
            }
            for uri in path.get('optimal_path_uris', [])
        ]
        enriched.append({
            **path,
            'target_label': labels.get(target_uri, target_uri.split('/')[-1]),
            'stepping_stones': stepping_stones,
        })
    return enriched
