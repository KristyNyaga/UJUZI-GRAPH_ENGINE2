from functools import wraps

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect

from .models import EscoSkill, JobSeeker, Resume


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
            return redirect('logout')
        request.job_seeker = job_seeker
        return view_func(request, *args, **kwargs)
    return wrapper


def get_user_resume(job_seeker, resume_id):
    return get_object_or_404(Resume, resume_id=resume_id, user=job_seeker)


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
