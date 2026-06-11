"""Load Master_Skills_Dictionary.csv into in-memory lookup tables."""
from __future__ import annotations

import csv
import os
from typing import Dict, List, Set

from ujuzi_graph.config import LEGACY_SKILLS_PROTOTYPE, MASTER_SKILLS_DICTIONARY

TAXONOMY: Dict[str, Dict] = {} # skill metadata (for layer 3 normalization & layer 2 grounding )
EXTRACTION_TAXONOMY: Dict[str, Dict] = {} 
PREFERRED_LABELS: List[str] = []
_CV_SKILL_SEEDS: Set[str] = set() # whitelist of common CV skill tokens


def _load_cv_skill_seeds() -> Set[str]:
    """Prototype + common CV tokens used to trim Layer 2 matching in fast mode."""
    seeds: Set[str] = set()
    if LEGACY_SKILLS_PROTOTYPE.exists():
        with open(LEGACY_SKILLS_PROTOTYPE, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                preferred = row.get("preferredLabel", "").strip()
                if preferred:
                    seeds.add(preferred.lower())
                for alt in row.get("altLabels", "").split("|"):
                    alt = alt.strip()
                    if alt:
                        seeds.add(alt.lower())
    return seeds


def _include_in_extraction(row: Dict[str, str], preferred: str) -> bool:
    mode = os.getenv("UJUZI_EXTRACTION_MODE", "fast").lower()
    if mode == "full":
        return True

    source = (row.get("source") or "esco").strip()
    if source in ("ujuzi_local", "ujuzi_bridge"):
        return True
    if (row.get("reuse_level") or "").strip() == "transversal":
        return True
    return preferred.lower() in _CV_SKILL_SEEDS


def _register_taxonomy_entry(
    target: Dict[str, Dict],
    preferred: str,
    alt_raw: str,
    meta: Dict,
) -> None:
    target[preferred.lower()] = meta
    if alt_raw:
        for alt in alt_raw.split("|"):
            alt_clean = alt.strip()
            if alt_clean:
                target[alt_clean.lower()] = meta


def load_taxonomy(csv_path: str | None = None) -> None:
    """Load Master Skills Dictionary into a fast-lookup hash map at startup."""
    global TAXONOMY, EXTRACTION_TAXONOMY, PREFERRED_LABELS, _CV_SKILL_SEEDS

    path = csv_path or str(MASTER_SKILLS_DICTIONARY)
    TAXONOMY = {}
    EXTRACTION_TAXONOMY = {}
    PREFERRED_LABELS = []
    _CV_SKILL_SEEDS = _load_cv_skill_seeds()

    if not os.path.exists(path):
        print(f"[WARN] Taxonomy file not found at '{path}'. Using empty taxonomy.")
        return

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            preferred = row.get("preferredLabel", "").strip()
            alt_raw = row.get("altLabels", "").strip()
            category = row.get("category", "Unknown").strip()
            if not preferred:
                continue
            close_match_uri = (row.get("close_match_esco_uri") or "").strip() or None
            close_match_label = (row.get("close_match_label") or "").strip() or None
            close_match_score_raw = (row.get("close_match_score") or "").strip()
            close_match_score = None
            if close_match_score_raw:
                try:
                    close_match_score = float(close_match_score_raw)
                except ValueError:
                    close_match_score = None
            esco_uri = (row.get("esco_uri") or "").strip() or None
            meta = {
                "preferred": preferred,
                "category": category,
                "esco_uri": esco_uri,
                "source": (row.get("source") or "esco").strip() or "esco",
                "skill_type": (row.get("skill_type") or "").strip(),
                "reuse_level": (row.get("reuse_level") or "").strip(),
                "close_match_esco_uri": close_match_uri,
                "close_match_label": close_match_label,
                "close_match_score": close_match_score,
                "matching_uri": esco_uri or close_match_uri,
            }
            PREFERRED_LABELS.append(preferred)
            _register_taxonomy_entry(TAXONOMY, preferred, alt_raw, meta)
            if _include_in_extraction(row, preferred):
                _register_taxonomy_entry(EXTRACTION_TAXONOMY, preferred, alt_raw, meta)

    mode = os.getenv("UJUZI_EXTRACTION_MODE", "fast")
    print(
        f"[INFO] Taxonomy loaded: {len(PREFERRED_LABELS)} skills, {len(TAXONOMY)} lookup entries. "
        f"Layer 2 extraction ({mode}): {len(EXTRACTION_TAXONOMY)} lookup entries."
    )


load_taxonomy()
