"""
Layer 2 — SBERT semantic skill matching (optional).

Runs on CV lines PhraseMatcher did not already cover, grounded on taxonomy labels.
Enable: UJUZI_USE_SBERT=true (default when sentence-transformers is installed)
"""

from __future__ import annotations

import logging
import os
import re
import uuid
from typing import Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)

SBERT_MODEL_NAME = os.getenv(
    "UJUZI_SBERT_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
)
from ujuzi_graph.config import SBERT_MODEL_DIR as _SBERT_MODEL_DIR

SBERT_LOCAL_DIR = str(_SBERT_MODEL_DIR)
# Line-to-label cosine scores are much lower than label-to-label; 0.72 never fires.
SBERT_THRESHOLD = float(os.getenv("UJUZI_SBERT_THRESHOLD", "0.38"))
SBERT_IMPLICIT_THRESHOLD = float(os.getenv("UJUZI_SBERT_IMPLICIT_THRESHOLD", "0.45"))
SBERT_MAX_SKILLS_PER_LINE = int(os.getenv("UJUZI_SBERT_MAX_PER_LINE", "3"))
SBERT_IMPLICIT_MAX_PER_LINE = int(os.getenv("UJUZI_SBERT_IMPLICIT_MAX_PER_LINE", "2"))
MIN_LINE_LENGTH = 20
MIN_IMPLICIT_LINE_LENGTH = 25
# Skip lines that are mostly PII redaction tags.
_REDACTED_HEAVY_RE = re.compile(r"\[REDACTED_")

# Skip section headers and short noise lines.
_HEADER_RE = re.compile(
    r"^(?:PROFESSIONAL SUMMARY|WORK EXPERIENCE|EDUCATION|"
    r"TECHNICAL SKILLS|SKILLS|EXPERIENCE|REFERENCES)\s*$",
    re.IGNORECASE,
)
_SKILLS_SECTION_RE = re.compile(
    r"(?im)^(?:technical\s+skills|skills|technologies|tools|competencies|"
    r"key\s+skills|core\s+skills)\s*:?\s*$"
)
_EXPERIENCE_SECTION_RE = re.compile(
    r"(?im)^(?:work\s+experience|professional\s+experience|employment\s+history|"
    r"experience|industrial\s+attachment)\b"
)
_NEXT_SECTION_RE = re.compile(
    r"(?im)^(?:technical\s+skills|skills|education|certifications?|references|"
    r"projects|professional\s+summary)\s*:?\s*$"
)
_BULLET_LINE_RE = re.compile(r"^[-–•*]\s+")

_model = None
_label_cache: Optional[Tuple[object, object, List[str], Dict[str, Dict]]] = None
_init_error: Optional[str] = None


def sbert_available() -> bool:
    """True if sentence-transformers is importable."""
    try:
        import sentence_transformers  # noqa: F401
        return True
    except ImportError:
        return False


def sbert_status() -> Dict:
    """Diagnostics for /health."""
    enabled = use_sbert()
    local = _local_model_path()
    model_path = local or SBERT_MODEL_NAME
    status = {
        "enabled": enabled,
        "ready": sbert_ready(),
        "available": sbert_available(),
        "model": model_path if enabled else None,
        "model_source": "local" if local else "huggingface",
        "local_model_path": local,
        "threshold": SBERT_THRESHOLD,
        "implicit_threshold": SBERT_IMPLICIT_THRESHOLD,
        "implicit_enabled": use_sbert_implicit(),
        "error": _init_error,
    }
    if enabled and not local and not os.getenv("UJUZI_SBERT_ALLOW_DOWNLOAD"):
        status["hint"] = (
            "Download model to models/all-MiniLM-L6-v2 (see install_sbert_model.ps1)"
        )
    if enabled and sbert_available():
        try:
            if sbert_ready():
                _load_model()
                status["loaded"] = _model is not None
            else:
                status["loaded"] = False
        except Exception as exc:
            status["loaded"] = False
            status["error"] = str(exc)
    return status


def use_sbert() -> bool:
    return os.getenv("UJUZI_USE_SBERT", "true").lower() not in ("0", "false", "no")


def use_sbert_implicit() -> bool:
    return os.getenv("UJUZI_SBERT_IMPLICIT", "true").lower() not in ("0", "false", "no")


def sbert_implicit_ready() -> bool:
    return use_sbert_implicit() and sbert_ready()


def _local_model_path() -> Optional[str]:
    """Return path to bundled/downloaded model, or None if not on disk."""
    custom = os.getenv("UJUZI_SBERT_MODEL_PATH", "").strip()
    if custom and os.path.isdir(custom):
        return custom
    local = os.path.normpath(SBERT_LOCAL_DIR)
    if os.path.isfile(os.path.join(local, "config.json")):
        return local
    return None


def _resolve_model_path() -> str:
    """Prefer local model; HuggingFace hub only if explicitly allowed."""
    local = _local_model_path()
    if local:
        return local
    return SBERT_MODEL_NAME


def sbert_ready() -> bool:
    """
    True when SBERT can run without blocking on HuggingFace download.
    Default: local model required (avoids SSL failures on this machine).
    Set UJUZI_SBERT_ALLOW_DOWNLOAD=true to fetch from huggingface.co.
    """
    if not use_sbert() or not sbert_available():
        return False
    if _local_model_path():
        return True
    return os.getenv("UJUZI_SBERT_ALLOW_DOWNLOAD", "false").lower() in (
        "1", "true", "yes",
    )


def _load_model():
    global _model, _init_error
    if _model is not None:
        return _model
    try:
        from sentence_transformers import SentenceTransformer

        model_path = _resolve_model_path()
        _model = SentenceTransformer(model_path)
        _init_error = None
        logger.info("SBERT model loaded: %s", model_path)
    except Exception as exc:
        _init_error = str(exc)
        logger.warning("SBERT model load failed: %s", exc)
        raise
    return _model


def _skill_embed_text(preferred: str, category: str, phrases: List[str]) -> str:
    """Richer label text improves line-to-skill cosine similarity."""
    multi = [p for p in phrases if len(p.split()) >= 2]
    if multi:
        return max(multi, key=len)
    return f"{preferred} — {category} professional skill"


def _build_skill_label_texts(taxonomy: Dict[str, Dict]) -> Tuple[List[str], List[str]]:
    """One embedding per canonical skill (preferredLabel), with descriptive text."""
    by_preferred: Dict[str, Dict] = {}
    for phrase, meta in taxonomy.items():
        pref = meta["preferred"]
        by_preferred.setdefault(pref, {"category": meta["category"], "phrases": []})
        by_preferred[pref]["phrases"].append(phrase.strip())

    preferred_labels: List[str] = []
    embed_texts: List[str] = []
    for pref in sorted(by_preferred):
        info = by_preferred[pref]
        preferred_labels.append(pref)
        embed_texts.append(_skill_embed_text(pref, info["category"], info["phrases"]))
    return embed_texts, preferred_labels


def _build_label_embeddings(taxonomy: Dict[str, Dict]):
    """Embed canonical skill descriptions; cache keyed on taxonomy object."""
    global _label_cache

    if _label_cache is not None and _label_cache[3] is taxonomy:
        return _label_cache[0], _label_cache[1], _label_cache[2]

    model = _load_model()
    embed_texts, preferred_labels = _build_skill_label_texts(taxonomy)
    embeddings = model.encode(embed_texts, convert_to_tensor=True, show_progress_bar=False)
    _label_cache = (model, embeddings, preferred_labels, taxonomy)
    return model, embeddings, preferred_labels


def _iter_cv_lines(text: str) -> List[Dict]:
    """Split redacted CV into lines with character offsets."""
    lines: List[Dict] = []
    pos = 0
    for raw_line in text.splitlines():
        line_len_with_newline = len(raw_line) + 1
        stripped = raw_line.strip()
        if stripped:
            start = pos + raw_line.index(stripped)
            lines.append({
                "text": stripped,
                "start": start,
                "end": start + len(stripped),
            })
        pos += line_len_with_newline
    return lines


def _line_has_phrase_hit(
    line_start: int,
    line_end: int,
    phrase_hits: List[Dict],
) -> bool:
    for hit in phrase_hits:
        if hit["start"] < line_end and hit["end"] > line_start:
            return True
    return False


def _skills_section_ranges(text: str) -> List[Tuple[int, int]]:
    ranges: List[Tuple[int, int]] = []
    for m in _SKILLS_SECTION_RE.finditer(text):
        start = m.end()
        ranges.append((start, min(len(text), start + 900)))
    return ranges


def _in_skills_section(ranges: List[Tuple[int, int]], char_idx: int) -> bool:
    return any(start <= char_idx < end for start, end in ranges)


def _lines_for_sbert_implicit(text: str) -> List[Dict]:
    """Experience / job bullets only — skip skills lists and section headers."""
    lines = _iter_cv_lines(text)
    section_ranges = _skills_section_ranges(text)
    in_experience = False
    bullets: List[Dict] = []

    for line in lines:
        stripped = line["text"]
        if _in_skills_section(section_ranges, line["start"]):
            continue
        if _REDACTED_HEAVY_RE.search(stripped):
            continue
        if len(stripped) < MIN_IMPLICIT_LINE_LENGTH:
            continue

        if _EXPERIENCE_SECTION_RE.search(stripped) and not _BULLET_LINE_RE.match(stripped):
            in_experience = True
            continue
        if _NEXT_SECTION_RE.match(stripped):
            in_experience = False
            continue
        if not in_experience and not _BULLET_LINE_RE.match(stripped):
            continue
        if _HEADER_RE.match(stripped):
            continue

        bullets.append(line)

    return bullets


def _lines_for_sbert(text: str, phrase_hits: List[Dict]) -> List[Dict]:
    """Lines with no PhraseMatcher hit — candidates for semantic matching."""
    unmatched = []
    for line in _iter_cv_lines(text):
        if len(line["text"]) < MIN_LINE_LENGTH:
            continue
        if _HEADER_RE.match(line["text"]):
            continue
        if _REDACTED_HEAVY_RE.search(line["text"]):
            continue
        if _line_has_phrase_hit(line["start"], line["end"], phrase_hits):
            continue
        unmatched.append(line)
    return unmatched


def extract_sbert_skills(
    redacted_text: str,
    taxonomy: Dict[str, Dict],
    phrase_hits: List[Dict],
    already_found: Optional[Set[str]] = None,
    threshold: Optional[float] = None,
) -> List[Dict]:
    """
    SBERT pass on lines PhraseMatcher did not cover.
    Only returns skills present in taxonomy (via label index).
    """
    if not sbert_ready():
        return []

    threshold = threshold if threshold is not None else SBERT_THRESHOLD
    already_found = already_found or set()
    lines = _lines_for_sbert(redacted_text, phrase_hits)
    if not lines:
        return []

    from sentence_transformers import util

    model, label_embeddings, preferred_for_idx = _build_label_embeddings(taxonomy)
    found: Dict[str, Dict] = {}

    for line in lines:
        line_emb = model.encode(
            line["text"], convert_to_tensor=True, show_progress_bar=False
        )
        scores = util.cos_sim(line_emb, label_embeddings)[0]

        best_per_preferred: Dict[str, float] = {}
        for idx, score in enumerate(scores):
            pref = preferred_for_idx[idx]
            val = float(score)
            if val > best_per_preferred.get(pref, 0.0):
                best_per_preferred[pref] = val

        ranked = sorted(
            best_per_preferred.items(), key=lambda x: x[1], reverse=True
        )
        if not ranked or ranked[0][1] < threshold:
            continue
        # Require clear winner: top score must beat runner-up by a small margin.
        top_score = ranked[0][1]
        runner_up = ranked[1][1] if len(ranked) > 1 else 0.0
        if top_score - runner_up < 0.03:
            continue

        line_hits = 0
        for preferred, score in ranked:
            if score < threshold:
                break
            if preferred in already_found or preferred in found:
                continue
            entry = taxonomy.get(preferred.lower())
            if not entry:
                for meta in taxonomy.values():
                    if meta["preferred"] == preferred:
                        entry = meta
                        break
            if not entry:
                continue
            found[preferred] = {
                "skill_id": f"SKL-{uuid.uuid4().hex[:8].upper()}",
                "skill_name": preferred,
                "type": "Explicit",
                "extraction": "SBERT-Semantic-Match",
                "category": entry["category"],
                "matched_token": line["text"][:100],
                "confidence": round(min(score, 0.95), 2),
            }
            line_hits += 1
            if line_hits >= SBERT_MAX_SKILLS_PER_LINE:
                break

    return sorted(found.values(), key=lambda s: s["skill_name"])


def extract_sbert_implicit_skills(
    redacted_text: str,
    taxonomy: Dict[str, Dict],
    already_found: Optional[Set[str]] = None,
    threshold: Optional[float] = None,
) -> List[Dict]:
    """
    SBERT semantic inference on experience bullets (implicit skills).
    Uses a higher threshold than explicit SBERT to reduce false positives.
    """
    if not sbert_implicit_ready():
        return []

    threshold = threshold if threshold is not None else SBERT_IMPLICIT_THRESHOLD
    already_found = already_found or set()
    lines = _lines_for_sbert_implicit(redacted_text)
    if not lines:
        return []

    from sentence_transformers import util

    model, label_embeddings, preferred_for_idx = _build_label_embeddings(taxonomy)
    found: Dict[str, Dict] = {}

    for line in lines:
        line_emb = model.encode(
            line["text"], convert_to_tensor=True, show_progress_bar=False
        )
        scores = util.cos_sim(line_emb, label_embeddings)[0]

        best_per_preferred: Dict[str, float] = {}
        for idx, score in enumerate(scores):
            pref = preferred_for_idx[idx]
            val = float(score)
            if val > best_per_preferred.get(pref, 0.0):
                best_per_preferred[pref] = val

        ranked = sorted(best_per_preferred.items(), key=lambda x: x[1], reverse=True)
        if not ranked or ranked[0][1] < threshold:
            continue
        top_score = ranked[0][1]
        runner_up = ranked[1][1] if len(ranked) > 1 else 0.0
        if top_score - runner_up < 0.04:
            continue

        line_hits = 0
        for preferred, score in ranked:
            if score < threshold:
                break
            if preferred in already_found or preferred in found:
                continue
            entry = taxonomy.get(preferred.lower())
            if not entry:
                for meta in taxonomy.values():
                    if meta["preferred"] == preferred:
                        entry = meta
                        break
            if not entry:
                continue
            found[preferred] = {
                "skill_id": f"SKL-{uuid.uuid4().hex[:8].upper()}",
                "skill_name": preferred,
                "type": "Implicit",
                "extraction": "SBERT-Implicit-Inference",
                "category": entry["category"],
                "matched_token": line["text"][:100],
                "confidence": round(min(score * 0.92, 0.88), 2),
            }
            line_hits += 1
            if line_hits >= SBERT_IMPLICIT_MAX_PER_LINE:
                break

    return sorted(found.values(), key=lambda s: s["skill_name"])
