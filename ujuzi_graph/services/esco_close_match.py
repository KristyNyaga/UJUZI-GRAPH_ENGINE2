"""
Offline SBERT linking: ujuzi_local skills without esco_uri -> closest ESCO concept.

Used at dictionary build time (not per CV request). Keeps provenance via
close_match_* columns; Component 2 uses matching_uri = esco_uri or close_match_esco_uri.
"""

from __future__ import annotations

import csv
import hashlib
import os
import pickle
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ujuzi_graph.config import (
    CACHE_DIR,
    EMBEDDING_CACHE,
    ESCO_DIR,
)

# Fast pool (~1.4k). skills_en is loaded only for named supplements (e.g. process payments).
ESCO_FILES = (
    "digitalSkillsCollection_en.csv",
    "transversalSkillsCollection_en.csv",
)

# Parent concepts referenced in digital collection but absent as rows there.
SKILLS_EN_SUPPLEMENT_LABELS = (
    "process payments",
    "carry out financial transactions",
    "trace financial transactions",
)

CLOSE_MATCH_THRESHOLD = float(os.getenv("UJUZI_ESCO_CLOSE_MATCH_THRESHOLD", "0.40"))

# Curated overrides where SBERT misses brand/local terms (score stored as "manual").
MANUAL_CLOSE_MATCHES: Dict[str, Tuple[str, str]] = {
    "M-Pesa": (
        "http://data.europa.eu/esco/skill/bdcac0c8-b77a-4640-9eaf-c0cf3efd1e23",
        "process payments",
    ),
    "PesaLink": (
        "http://data.europa.eu/esco/skill/84f583f4-f32a-4202-9b92-e25f0c978410",
        "core banking software",
    ),
}

# Enrich short local labels so SBERT compares meaning, not acronyms (e.g. M-Pesa vs "mobility").
CATEGORY_HINTS: Dict[str, str] = {
    "Fintech": "financial technology electronic payments banking transactions",
    "DevOps": "software deployment infrastructure automation containers cloud",
    "Cloud": "cloud computing infrastructure services",
    "Databases": "database management storage systems",
    "Web Frameworks": "web application development frameworks",
    "Programming Languages": "software programming development",
    "Machine Learning": "artificial intelligence machine learning data science",
    "Data": "data engineering analytics pipelines",
    "Mobile": "mobile application development",
    "Architecture": "software architecture APIs distributed systems",
    "Soft Skills": "workplace interpersonal professional skills",
}

LOCAL_SKILL_HINTS: Dict[str, str] = {
    "m-pesa": "Safaricom mobile money electronic payment processing Kenya fintech",
    "pesalink": "inter-bank bank transfer API payment integration Kenya banking",
    "rest api": "RESTful web API HTTP services software integration",
    "ci/cd": "continuous integration continuous deployment software delivery pipeline",
    "graphql": "GraphQL API query language web services",
    "microservices": "microservices distributed software architecture",
}


def resolve_matching_uri(meta: Dict) -> Optional[str]:
    """ESCO URI for career matching: direct ESCO first, else SBERT close match."""
    direct = (meta.get("esco_uri") or "").strip() or None
    if direct:
        return direct
    close = (meta.get("close_match_esco_uri") or "").strip() or None
    return close


def match_type(meta: Dict) -> str:
    if (meta.get("esco_uri") or "").strip():
        return "esco"
    if (meta.get("close_match_esco_uri") or "").strip():
        return "close_match"
    return "none"


def _norm_alts(raw: str) -> List[str]:
    if not raw:
        return []
    seen = set()
    parts: List[str] = []
    for piece in raw.replace("\n", "|").split("|"):
        p = piece.strip()
        key = p.lower()
        if p and key not in seen:
            seen.add(key)
            parts.append(p)
    return parts


def _category(broader: str) -> str:
    if not broader:
        return ""
    return broader.split("|")[0].strip()


def build_local_embed_text(row: Dict[str, str]) -> str:
    """Rich text for a ujuzi_local skill row."""
    preferred = (row.get("preferredLabel") or "").strip()
    category = (row.get("category") or "").strip()
    alts = _norm_alts(row.get("altLabels") or "")
    parts = [preferred] + alts[:6]
    if category:
        parts.append(category)
        hint = CATEGORY_HINTS.get(category)
        if hint:
            parts.append(hint)
    skill_hint = LOCAL_SKILL_HINTS.get(preferred.lower())
    if skill_hint:
        parts.append(skill_hint)
    return " | ".join(parts)


def build_esco_embed_text(
    preferred: str,
    alt_labels: str,
    category: str,
    description: str,
) -> str:
    """Rich text for an ESCO concept."""
    alts = _norm_alts(alt_labels)[:5]
    parts = [preferred] + alts
    if category:
        parts.append(category)
    desc = (description or "").strip()
    if desc:
        parts.append(desc[:240])
    return " | ".join(parts)


def _row_from_esco_raw(raw: Dict[str, str], seen_uri: set[str]) -> Optional[Dict[str, str]]:
    uri = (raw.get("conceptUri") or "").strip()
    preferred = (raw.get("preferredLabel") or "").strip()
    if not uri or not preferred or uri in seen_uri:
        return None
    seen_uri.add(uri)
    broader = raw.get("broaderConceptPT") or raw.get("broaderConcept") or ""
    return {
        "preferredLabel": preferred,
        "altLabels": (raw.get("altLabels") or "").strip(),
        "category": _category(broader),
        "description": (raw.get("description") or raw.get("definition") or "").strip(),
        "esco_uri": uri,
    }


def _load_skills_en_supplements(esco_dir: Path, seen_uri: set[str]) -> List[Dict[str, str]]:
    """Pull a few full-ESCO parent skills not present in digital/transversal files."""
    path = esco_dir / "skills_en.csv"
    if not path.exists():
        return []

    wanted = {label.lower() for label in SKILLS_EN_SUPPLEMENT_LABELS}
    supplements: List[Dict[str, str]] = []

    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        for raw in csv.DictReader(f):
            preferred = (raw.get("preferredLabel") or "").strip()
            if preferred.lower() not in wanted:
                continue
            row = _row_from_esco_raw(raw, seen_uri)
            if row:
                supplements.append(row)
    return supplements


def load_esco_candidates(
    esco_dir: Path = ESCO_DIR,
) -> List[Dict[str, str]]:
    """ESCO rows for similarity search (digital + transversal + small supplements)."""
    rows: List[Dict[str, str]] = []
    seen_uri: set[str] = set()

    for fname in ESCO_FILES:
        path = esco_dir / fname
        if not path.exists():
            raise FileNotFoundError(f"Missing ESCO file: {path}")

        with open(path, newline="", encoding="utf-8", errors="replace") as f:
            for raw in csv.DictReader(f):
                row = _row_from_esco_raw(raw, seen_uri)
                if row:
                    rows.append(row)

    rows.extend(_load_skills_en_supplements(esco_dir, seen_uri))
    return rows


def _embedding_cache_key(esco_candidates: List[Dict[str, str]]) -> str:
    parts = [f"{len(esco_candidates)}"]
    for path in (ESCO_DIR / f for f in ESCO_FILES):
        if path.exists():
            parts.append(f"{path.name}:{path.stat().st_mtime_ns}")
    supp = ESCO_DIR / "skills_en.csv"
    if supp.exists():
        parts.append(f"skills_en.csv:{supp.stat().st_mtime_ns}")
    return hashlib.sha256("|".join(parts).encode()).hexdigest()[:16]


def _encode_texts(texts: List[str], batch_size: int = 64):
    from ujuzi_graph.services.sbert_extraction import _load_model

    model = _load_model()
    return model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=False,
        batch_size=batch_size,
    )


def _get_esco_embeddings(esco_candidates: List[Dict[str, str]]):
    cache_key = _embedding_cache_key(esco_candidates)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    if EMBEDDING_CACHE.exists():
        try:
            with open(EMBEDDING_CACHE, "rb") as f:
                cached = pickle.load(f)
            if cached.get("key") == cache_key:
                return cached["embeddings"]
        except Exception:
            pass

    esco_texts = [
        build_esco_embed_text(
            r["preferredLabel"],
            r.get("altLabels", ""),
            r.get("category", ""),
            r.get("description", ""),
        )
        for r in esco_candidates
    ]
    embeddings = _encode_texts(esco_texts)
    with open(EMBEDDING_CACHE, "wb") as f:
        pickle.dump({"key": cache_key, "embeddings": embeddings}, f)
    return embeddings


def apply_manual_close_match(preferred: str) -> Optional[Dict[str, str]]:
    hit = MANUAL_CLOSE_MATCHES.get(preferred)
    if not hit:
        return None
    uri, label = hit
    return {
        "close_match_esco_uri": uri,
        "close_match_label": label,
        "close_match_score": "manual",
    }


def find_close_matches(
    local_rows: List[Dict[str, str]],
    esco_candidates: Optional[List[Dict[str, str]]] = None,
    threshold: float = CLOSE_MATCH_THRESHOLD,
    top_k: int = 3,
) -> Dict[str, Dict[str, object]]:
    """
    Return {preferredLabel: {close_match_esco_uri, close_match_label, close_match_score, top_candidates}}.
  """
    from ujuzi_graph.services.sbert_extraction import sbert_ready

    if not sbert_ready():
        raise RuntimeError(
            "SBERT model not available. Place model in models/all-MiniLM-L6-v2 "
            "or set UJUZI_SBERT_ALLOW_DOWNLOAD=true."
        )

    if esco_candidates is None:
        esco_candidates = load_esco_candidates()

    if not local_rows:
        return {}

    local_texts = [build_local_embed_text(r) for r in local_rows]
    local_emb = _encode_texts(local_texts)
    esco_emb = _get_esco_embeddings(esco_candidates)

    try:
        from sentence_transformers import util
    except ImportError as exc:
        raise RuntimeError("sentence-transformers is required for ESCO close matching") from exc

    sim = util.cos_sim(local_emb, esco_emb)

    results: Dict[str, Dict[str, object]] = {}
    for i, local_row in enumerate(local_rows):
        scores = sim[i]
        k = min(top_k, len(esco_candidates))
        top_idx = scores.topk(k).indices.tolist()
        top_scores = scores.topk(k).values.tolist()

        candidates = [
            {
                "label": esco_candidates[j]["preferredLabel"],
                "esco_uri": esco_candidates[j]["esco_uri"],
                "score": round(float(top_scores[n]), 4),
            }
            for n, j in enumerate(top_idx)
        ]

        best = candidates[0]
        preferred = local_row["preferredLabel"]
        entry: Dict[str, object] = {
            "top_candidates": candidates,
            "close_match_esco_uri": "",
            "close_match_label": "",
            "close_match_score": "",
        }
        if best["score"] >= threshold:
            entry["close_match_esco_uri"] = best["esco_uri"]
            entry["close_match_label"] = best["label"]
            entry["close_match_score"] = f"{best['score']:.4f}"

        results[preferred] = entry

    return results


def apply_close_matches_to_rows(
    rows: List[Dict[str, str]],
    threshold: float = CLOSE_MATCH_THRESHOLD,
    preserve_existing: bool = True,
) -> Tuple[List[Dict[str, str]], Dict[str, int]]:
    """
    Fill close_match_* on ujuzi_local rows with empty esco_uri.
    Returns updated rows and stats.
    """
    local_targets = [
        r for r in rows
        if (r.get("source") or "").strip() == "ujuzi_local"
        and not (r.get("esco_uri") or "").strip()
    ]

    if not local_targets:
        return rows, {"linked": 0, "skipped": 0, "preserved": 0, "below_threshold": 0}

    matches = find_close_matches(local_targets, threshold=threshold)
    stats = {"linked": 0, "skipped": 0, "preserved": 0, "below_threshold": 0}

    for row in rows:
        if (row.get("source") or "").strip() != "ujuzi_local":
            continue
        if (row.get("esco_uri") or "").strip():
            continue

        preferred = row.get("preferredLabel", "")
        if preserve_existing and (row.get("close_match_esco_uri") or "").strip():
            stats["preserved"] += 1
            continue

        manual = apply_manual_close_match(preferred)
        if manual:
            row.update(manual)
            stats["linked"] += 1
            continue

        match = matches.get(preferred)
        if not match:
            stats["skipped"] += 1
            continue

        if match.get("close_match_esco_uri"):
            row["close_match_esco_uri"] = match["close_match_esco_uri"]
            row["close_match_label"] = match["close_match_label"]
            row["close_match_score"] = match["close_match_score"]
            stats["linked"] += 1
        else:
            row["close_match_esco_uri"] = ""
            row["close_match_label"] = ""
            row["close_match_score"] = ""
            stats["below_threshold"] += 1

    return rows, stats
