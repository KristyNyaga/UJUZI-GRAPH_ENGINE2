"""JSON API + dashboard — Django views for the CV pipeline app."""
from __future__ import annotations

import json

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from cv_pipeline.schemas import CareerMatchRequest
from cv_pipeline.services import (
    get_health_status,
    get_taxonomy_stats,
    run_career_match,
    run_cv_pipeline,
)
from recommender.utils import get_job_seeker


def _json_error(message, status=422):
    return JsonResponse({"detail": message}, status=status)


@require_GET
def nlpengine(request):
    """NLP / CV skill extraction dashboard (Component 1 dark UI)."""
    return render(request, "cv_pipeline/nlpengine.html")


@require_GET
def dashboard(request):
    """Alias for nlpengine — same dashboard at /"""
    return render(request, "cv_pipeline/nlpengine.html")


@csrf_exempt
@require_POST
def process_cv(request):
    """POST /process-cv — Layers 1–4 pipeline."""
    cv_text = request.POST.get("cv_text", "")
    if not cv_text or len(cv_text.strip()) < 20:
        return _json_error("CV text is too short or empty.")

    result = run_cv_pipeline(cv_text)
    return JsonResponse(result.model_dump())


@csrf_exempt
@require_POST
def career_match(request):
    """POST /career-match — hand off to recommender app."""
    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
        payload = CareerMatchRequest.model_validate(body)
    except (json.JSONDecodeError, ValueError) as exc:
        return _json_error(f"Invalid JSON body: {exc}")

    matching_uris = [s.matching_uri for s in payload.skills_for_matching if s.matching_uri]
    if not matching_uris:
        return _json_error("No matching_uri values in skills_for_matching.")

    job_seeker = get_job_seeker(request.user) if request.user.is_authenticated else None

    try:
        result = run_career_match(
            matching_uris,
            top_n=payload.top_n,
            pipeline_id=payload.pipeline_id,
            extraction_snapshot=payload.extraction_snapshot,
            job_seeker=job_seeker,
        )
    except Exception as exc:
        return _json_error(
            f"Career engine error: {exc}. Is PostgreSQL running?",
            status=503,
        )

    if result.get("error"):
        return JsonResponse(result, status=422)

    if result.get("resume_id"):
        request.session["career_resume_id"] = result["resume_id"]

    return JsonResponse(result)


@require_GET
def taxonomy_stats(request):
    return JsonResponse(get_taxonomy_stats())


@require_GET
def health(request):
    return JsonResponse(get_health_status())
