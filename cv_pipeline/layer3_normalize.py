"""Layer 3 — map extracted skills to canonical taxonomy entries."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Set

from ujuzi_graph.taxonomy.loader import TAXONOMY


def normalize_skills(skills: List[Dict]) -> List[Dict]:
    """Map extracted skills to canonical preferredLabel entries."""
    normalized: List[Dict] = []
    seen: Set[str] = set()
    ts = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    for skill in skills:
        raw_name = skill["skill_name"]
        lookup = raw_name.lower().strip()
        if lookup in TAXONOMY:
            meta = TAXONOMY[lookup]
            canonical = meta["preferred"]
            category = meta["category"]
            esco_uri = meta.get("esco_uri")
            source = meta.get("source", "esco")
            close_match_uri = meta.get("close_match_esco_uri")
            close_match_label = meta.get("close_match_label")
            close_match_score = meta.get("close_match_score")
            matching_uri = meta.get("matching_uri")
            match_type = "esco" if esco_uri else ("close_match" if close_match_uri else "none")
        else:
            canonical = raw_name
            category = skill.get("category", "Inferred")
            esco_uri = None
            source = "inferred"
            close_match_uri = None
            close_match_label = None
            close_match_score = None
            matching_uri = None
            match_type = "none"

        if canonical in seen:
            continue
        seen.add(canonical)

        normalized.append({
            **skill,
            "skill_name": canonical,
            "category": category,
            "esco_uri": esco_uri,
            "source": source,
            "close_match_esco_uri": close_match_uri,
            "close_match_label": close_match_label,
            "close_match_score": close_match_score,
            "matching_uri": matching_uri,
            "match_type": match_type,
            "normalized": True,
            "normalization_ts": ts,
        })
    return normalized
