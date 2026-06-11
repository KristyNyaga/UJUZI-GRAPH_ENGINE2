"""
Pipeline orchestration (parallel to component_2/recommender/services.py).

Views call these functions — business logic stays out of HTTP handlers.
"""
from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from cv_pipeline.layer1_pii import redact_pii
from cv_pipeline.layer3_normalize import normalize_skills
from cv_pipeline.layer4_profile import build_skill_profile
from cv_pipeline.schemas import CVResponse
from ujuzi_graph.services.skill_extraction import run_hybrid_extraction
from ujuzi_graph.taxonomy.loader import EXTRACTION_TAXONOMY, TAXONOMY


def _app_version() -> str:
    try:
        from django.conf import settings

        return getattr(settings, "APP_VERSION", "1.0.0")
    except Exception:
        return "1.0.0"


def _extraction_mode() -> str:
    import os

    try:
        from django.conf import settings

        return getattr(settings, "EXTRACTION_MODE", "fast")
    except Exception:
        return os.getenv("UJUZI_EXTRACTION_MODE", "fast")


def run_cv_pipeline(cv_text: str) -> CVResponse:
    """Execute Layers 1–4 and return the full API response."""
    t_start = time.time()
    pipeline_id = f"UJUZI-{uuid.uuid4().hex[:12].upper()}"

    redacted_text, pii_log, pii_engine = redact_pii(cv_text)
    layer_1 = {
        "layer": "Preprocessing & PII Redaction",
        "compliance": "Kenya DPA 2019 — PASS",
        "pii_engine": pii_engine,
        "original_length": len(cv_text),
        "redacted_length": len(redacted_text),
        "pii_items_found": len(pii_log),
        "pii_log": pii_log,
        "redacted_text": redacted_text,
    }

    layer_2 = run_hybrid_extraction(
        redacted_text,
        TAXONOMY,
        match_taxonomy=EXTRACTION_TAXONOMY or TAXONOMY,
        lookup_taxonomy=TAXONOMY,
    )
    all_raw_skills = layer_2["explicit_skills"] + layer_2["implicit_skills"]

    normalized_skills = normalize_skills(all_raw_skills)
    skill_profile = build_skill_profile(pipeline_id, normalized_skills)

    processing_ms = int((time.time() - t_start) * 1000)

    return CVResponse(
        pipeline_id=pipeline_id,
        timestamp=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        processing_time_ms=processing_ms,
        layer_1_pii=layer_1,
        layer_2_extraction=layer_2,
        layer_3_normalized=normalized_skills,
        layer_4_profile=skill_profile,
    )


def run_career_match(
    matching_uris: List[str],
    *,
    top_n: int = 5,
    pipeline_id: Optional[str] = None,
    extraction_snapshot: Optional[Dict[str, Any]] = None,
    job_seeker=None,
) -> Dict[str, Any]:
    """Hand off matching URIs to the career graph engine."""
    from cv_pipeline.career_handoff import match_careers

    return match_careers(
        matching_uris,
        top_n=top_n,
        pipeline_id=pipeline_id,
        extraction_snapshot=extraction_snapshot,
        job_seeker=job_seeker,
    )


def get_taxonomy_stats() -> Dict[str, Any]:
    from ujuzi_graph.taxonomy.loader import PREFERRED_LABELS

    categories: Dict[str, int] = {}
    for entry in TAXONOMY.values():
        cat = entry["category"]
        categories[cat] = categories.get(cat, 0) + 1
    return {
        "total_preferred_labels": len(PREFERRED_LABELS),
        "total_lookup_entries": len(TAXONOMY),
        "categories": categories,
    }


def get_health_status() -> Dict[str, Any]:
    pii_status = {"engine": "regex-fallback"}
    try:
        from ujuzi_graph.services.pii_redaction import presidio_status

        pii_status = presidio_status()
    except ImportError:
        pass

    sbert_info = {"enabled": False, "available": False}
    try:
        from ujuzi_graph.services.sbert_extraction import sbert_status

        sbert_info = sbert_status()
    except ImportError:
        pass

    ner_info = {"enabled": False, "available": False}
    try:
        from ujuzi_graph.services.bert_ner_extraction import bert_ner_status

        ner_info = bert_ner_status()
    except ImportError:
        pass

    from ujuzi_graph.taxonomy.loader import PREFERRED_LABELS

    return {
        "status": "ok",
        "service": "ujuzi-graph",
        "version": _app_version(),
        "taxonomy": {
            "total_skills": len(PREFERRED_LABELS),
            "lookup_entries": len(TAXONOMY),
            "extraction_mode": _extraction_mode(),
            "extraction_lookup_entries": len(EXTRACTION_TAXONOMY),
        },
        "pii_redaction": pii_status,
        "sbert_extraction": sbert_info,
        "bert_ner_extraction": ner_info,
    }
