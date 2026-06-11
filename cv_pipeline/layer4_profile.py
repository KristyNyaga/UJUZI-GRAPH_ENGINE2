"""Layer 4 — build machine-readable skill profile JSON."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List


def build_skill_profile(pipeline_id: str, normalized_skills: List[Dict]) -> Dict:
    """Full profile + slim skills_for_matching handoff payload."""
    return {
        "profile_id": pipeline_id,
        "schema_version": "ujuzi_graph_v1.0",
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "skills": [
            {
                "skill_id": s["skill_id"],
                "skill_name": s["skill_name"],
                "esco_uri": s.get("esco_uri"),
                "close_match_esco_uri": s.get("close_match_esco_uri"),
                "close_match_label": s.get("close_match_label"),
                "close_match_score": s.get("close_match_score"),
                "matching_uri": s.get("matching_uri"),
                "match_type": s.get("match_type", "none"),
                "source": s.get("source", "esco"),
                "type": s["type"],
                "category": s["category"],
                "confidence": s["confidence"],
                "extraction": s["extraction"],
            }
            for s in normalized_skills
        ],
        "skills_for_matching": [
            {
                "skill_name": s["skill_name"],
                "matching_uri": s.get("matching_uri"),
                "match_type": s.get("match_type", "none"),
            }
            for s in normalized_skills
            if s.get("matching_uri")
        ],
        "summary": {
            "total_skills": len(normalized_skills),
            "explicit_count": sum(1 for s in normalized_skills if s["type"] == "Explicit"),
            "implicit_count": sum(1 for s in normalized_skills if s["type"] == "Implicit"),
            "esco_matched_count": sum(
                1 for s in normalized_skills if s.get("match_type") == "esco"
            ),
            "close_match_count": sum(
                1 for s in normalized_skills if s.get("match_type") == "close_match"
            ),
            "unmatched_count": sum(
                1 for s in normalized_skills if s.get("match_type") == "none"
            ),
            "categories": list({s["category"] for s in normalized_skills}),
        },
    }
