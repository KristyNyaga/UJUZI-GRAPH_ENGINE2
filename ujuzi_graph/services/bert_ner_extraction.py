"""
Layer 2 — Fine-tuned DistilBERT NER for explicit skill span detection.

Model: models/skill-ner (train via training/train_skill_ner.py)
Enable: UJUZI_USE_BERT_NER=true (default when model exists)
"""

from __future__ import annotations

import logging
import os
import re
import uuid
from typing import Dict, List, Optional, Set

logger = logging.getLogger(__name__)

from ujuzi_graph.config import NER_MODEL_DIR as _NER_MODEL_DIR

NER_MODEL_DIR = str(_NER_MODEL_DIR)

_pipeline = None
_init_error: Optional[str] = None


def bert_ner_available() -> bool:
    try:
        import transformers  # noqa: F401
        return True
    except ImportError:
        return False


def use_bert_ner() -> bool:
    return os.getenv("UJUZI_USE_BERT_NER", "true").lower() not in ("0", "false", "no")


def _model_path() -> Optional[str]:
    custom = os.getenv("UJUZI_NER_MODEL_PATH", "").strip()
    if custom and os.path.isfile(os.path.join(custom, "config.json")):
        return custom
    local = os.path.normpath(NER_MODEL_DIR)
    if os.path.isfile(os.path.join(local, "config.json")):
        return local
    return None


def bert_ner_ready() -> bool:
    return use_bert_ner() and bert_ner_available() and _model_path() is not None


def bert_ner_status() -> Dict:
    path = _model_path()
    status = {
        "enabled": use_bert_ner(),
        "ready": bert_ner_ready(),
        "available": bert_ner_available(),
        "model_path": path,
        "error": _init_error,
    }
    if use_bert_ner() and bert_ner_available() and path:
        try:
            _load_pipeline()
            status["loaded"] = _pipeline is not None
        except Exception as exc:
            status["loaded"] = False
            status["error"] = str(exc)
    elif use_bert_ner() and not path:
        status["hint"] = "Train model: py -3.9 training/train_skill_ner.py"
    return status


def _load_pipeline():
    global _pipeline, _init_error
    if _pipeline is not None:
        return _pipeline
    from transformers import pipeline

    path = _model_path()
    if not path:
        raise FileNotFoundError("skill-ner model not found")
    _pipeline = pipeline(
        "token-classification",
        model=path,
        tokenizer=path,
        aggregation_strategy="simple",
    )
    _init_error = None
    logger.info("BERT NER model loaded: %s", path)
    return _pipeline


def _normalize_span(word: str) -> str:
    return word.replace("##", "").strip()


def _lookup_taxonomy(span: str, taxonomy: Dict[str, Dict]) -> Optional[Dict]:
    key = span.lower().strip()
    if key in taxonomy:
        return taxonomy[key]
    for meta in taxonomy.values():
        if meta["preferred"].lower() == key:
            return meta
    return None


def _expand_span_in_text(text: str, ent_word: str, ent_start: int) -> str:
    """Recover full skill phrase from surrounding text when subwords are merged."""
    # Try to match multi-word skills at entity position
    window = text[max(0, ent_start - 5) : ent_start + 80]
    return ent_word.strip()


def _chunks_for_ner(
    redacted_text: str, phrase_hits: Optional[List[Dict]] = None
) -> List[str]:
    """Lines without PhraseMatcher coverage — same filter as SBERT."""
    from ujuzi_graph.services.sbert_extraction import _lines_for_sbert

    if phrase_hits is not None:
        return [ln["text"] for ln in _lines_for_sbert(redacted_text, phrase_hits)]

    chunks: List[str] = []
    for line in redacted_text.splitlines():
        line = line.strip()
        if len(line) >= 8 and not line.startswith("[REDACTED_"):
            chunks.append(line)
    return chunks or [redacted_text[:2000]]


def extract_bert_ner_skills(
    redacted_text: str,
    taxonomy: Dict[str, Dict],
    already_found: Optional[Set[str]] = None,
    phrase_hits: Optional[List[Dict]] = None,
    min_score: Optional[float] = None,
) -> List[Dict]:
    """
    Run fine-tuned NER on redacted CV lines; keep spans that map to taxonomy.
    When phrase_hits is provided, only processes lines PhraseMatcher did not cover.
    """
    if not bert_ner_ready():
        return []

    already_found = already_found or set()
    min_score = float(os.getenv("UJUZI_NER_MIN_SCORE", "0.75")) if min_score is None else min_score

    ner = _load_pipeline()
    found: Dict[str, Dict] = {}
    chunks = _chunks_for_ner(redacted_text, phrase_hits)

    for chunk in chunks:
        try:
            entities = ner(chunk)
        except Exception as exc:
            logger.warning("BERT NER inference failed on chunk: %s", exc)
            continue

        for ent in entities:
            if ent.get("entity_group") != "SKILL" and "SKILL" not in str(ent.get("entity", "")):
                continue
            score = float(ent.get("score", 0))
            if score < min_score:
                continue
            span = _normalize_span(ent.get("word", ""))
            if len(span) < 2:
                continue
            entry = _lookup_taxonomy(span, taxonomy)
            if not entry:
                # Try expanding with adjacent text for multi-token skills
                start = int(ent.get("start", 0))
                end = int(ent.get("end", len(chunk)))
                expanded = chunk[max(0, start - 10) : min(len(chunk), end + 20)].strip()
                for phrase, meta in taxonomy.items():
                    if len(phrase) < 3:
                        continue
                    if re.search(r"\b" + re.escape(phrase) + r"\b", expanded, re.I):
                        entry = meta
                        span = phrase
                        break
            if not entry:
                continue
            preferred = entry["preferred"]
            if preferred in already_found or preferred in found:
                continue
            found[preferred] = {
                "skill_id": f"SKL-{uuid.uuid4().hex[:8].upper()}",
                "skill_name": preferred,
                "type": "Explicit",
                "extraction": "BERT-NER-Grounded",
                "category": entry["category"],
                "matched_token": span,
                "confidence": round(min(score, 0.98), 2),
            }

    return sorted(found.values(), key=lambda s: s["skill_name"])
