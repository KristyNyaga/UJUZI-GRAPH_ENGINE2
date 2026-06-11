"""Call recommender app directly — no FastAPI bridge or nested django.setup()."""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from recommender import graph_builder
from recommender.models import EscoSkill, JobSeeker, Resume
from recommender.utils import PIPELINE_USER_EMAIL
from recommender.services import process_and_save_resume, rank_jobs_and_find_gaps
from recommender.utils import enrich_missing_skills


def resume_skill_groups(resume_id) -> Dict[str, List[Dict[str, str]]]:
    """Explicit vs graph-inferred skills on a resume (for UI — not used in ranking)."""
    resume = Resume.objects.get(resume_id=resume_id)
    explicit: List[Dict[str, str]] = []
    implicit: List[Dict[str, str]] = []
    for rs in resume.skills.select_related("skill").all():
        entry = {"label": rs.skill.preferred_label, "uri": rs.skill.skill_uri}
        if rs.acquisition_source == "Explicit (NLP)":
            explicit.append(entry)
        else:
            implicit.append(entry)
    explicit.sort(key=lambda s: s["label"])
    implicit.sort(key=lambda s: s["label"])
    return {"explicit_skills": explicit, "implicit_skills": implicit}


def matching_uris_from_profile(layer_4_profile: Dict[str, Any]) -> List[str]:
    """URI list for recommender matching — skills_for_matching only."""
    seen: set[str] = set()
    uris: List[str] = []
    for item in layer_4_profile.get("skills_for_matching", []):
        uri = item.get("matching_uri")
        if uri and uri not in seen:
            seen.add(uri)
            uris.append(uri)
    return uris


def match_careers(
    matching_uris: List[str],
    *,
    top_n: int = 5,
    pipeline_id: Optional[str] = None,
    extraction_snapshot: Optional[Dict[str, Any]] = None,
    job_seeker: Optional[JobSeeker] = None,
) -> Dict[str, Any]:
    seen: set[str] = set()
    unique_uris: List[str] = []
    for uri in matching_uris:
        if uri and uri not in seen:
            seen.add(uri)
            unique_uris.append(uri)

    if not unique_uris:
        return {"error": "No matching URIs provided."}

    known = set(
        EscoSkill.objects.filter(skill_uri__in=unique_uris).values_list(
            "skill_uri", flat=True
        )
    )
    usable_uris = [uri for uri in unique_uris if uri in known]
    dropped = len(unique_uris) - len(usable_uris)

    if not usable_uris:
        return {
            "error": "None of the supplied URIs exist in the IT skill graph.",
            "input_uri_count": len(unique_uris),
            "dropped_uri_count": dropped,
        }

    if graph_builder.ACTIVE_GRAPH is None:
        graph_builder.build_memory_graph()

    if graph_builder.ACTIVE_GRAPH is None:
        return {"error": "Career graph engine failed to load."}

    profile_title = pipeline_id or f"Ujuzi Pipeline {uuid.uuid4().hex[:8]}"
    if job_seeker is not None:
        owner = job_seeker
    else:
        owner, _ = JobSeeker.objects.get_or_create(
            email=PIPELINE_USER_EMAIL,
            defaults={"first_name": "Pipeline", "last_name": "User"},
        )
    resume = Resume.objects.create(user=owner, profile_title=profile_title)

    # Her Phase 1–3: explicit ESCO URIs only (same as before).
    phase1 = process_and_save_resume(resume.resume_id, usable_uris)
    if phase1.get("error"):
        resume.delete()
        return phase1

    # Component 1 archive only — stored after her pipeline; not used by her algorithms.
    if extraction_snapshot is not None or pipeline_id:
        Resume.objects.filter(resume_id=resume.resume_id).update(
            extraction_snapshot=extraction_snapshot,
            pipeline_id=pipeline_id or "",
        )

    top_jobs = rank_jobs_and_find_gaps(resume.resume_id, top_n=top_n)
    if isinstance(top_jobs, dict) and top_jobs.get("error"):
        return {**top_jobs, "resume_id": str(resume.resume_id), "phase_1": phase1}

    jobs = [enrich_missing_skills(job) for job in top_jobs]
    skill_groups = resume_skill_groups(resume.resume_id)

    return {
        "status": "success",
        "resume_id": str(resume.resume_id),
        "pipeline_id": pipeline_id,
        "phase_1": phase1,
        "input_uri_count": len(unique_uris),
        "usable_uri_count": len(usable_uris),
        "dropped_uri_count": dropped,
        "explicit_skills": skill_groups["explicit_skills"],
        "implicit_skills": skill_groups["implicit_skills"],
        "top_jobs": jobs,
    }
