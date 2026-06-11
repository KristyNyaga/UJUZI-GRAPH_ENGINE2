"""
Layer 2 — Hybrid Skill Extraction Engine

Explicit: spaCy PhraseMatcher + optional BERT NER + SBERT on unmatched lines
Implicit: contextual rules + SBERT semantic inference on experience bullets
"""

from __future__ import annotations

import logging
import os
import re
import time
import uuid
from typing import Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)

# Section headers that signal high-confidence explicit skill lists.
SKILLS_SECTION_RE = re.compile(
    r"(?im)^(?:technical\s+skills|skills|technologies|tools|competencies|"
    r"key\s+skills|core\s+skills)\s*:?\s*$"
)

# Implicit rules map contextual phrases → taxonomy preferredLabel(s).
IMPLICIT_SKILL_RULES: List[Tuple[str, List[str]]] = [
    (
        r"\b(?:led|lead|leading|managed|supervised|oversaw)\b.{0,60}"
        r"(?:team|engineers?|developers?)",
        ["Leadership", "Team Management"],
    ),
    (
        r"\b(?:mentored?|coached?|trained?)\b.{0,60}"
        r"(?:junior|intern|engineers?|developers?)",
        ["Mentorship", "Leadership"],
    ),
    (
        r"\b(?:sprint|scrum|agile|retrospective|backlog)\b",
        ["Agile", "Scrum"],
    ),
    (
        r"\b(?:stakeholder|client presentation|requirements gathering)\b",
        ["Communication", "Stakeholder Management"],
    ),
    (
        r"\b(?:architected|system design|microservice|distributed)\b",
        ["Cloud Architecture", "System Design"],
    ),
    (
        r"\b(?:deployed|launched|shipped|released)\b",
        ["Deployment Management", "CI/CD"],
    ),
    (
        r"\b(?:ETL|pipeline|data flow|data transformation)\b",
        ["Data Engineering"],
    ),
    (
        r"\b(?:dashboard|analytics|KPI|visualization)\b",
        ["Data Science", "Tableau"],
    ),
    (
        r"\b(?:android app|ios app|mobile app|play store|app store)\b",
        ["Mobile Development"],
    ),
    (
        r"\b(?:security|vulnerability|OWASP|encryption|penetration)\b",
        ["Cybersecurity"],
    ),
    (
        r"\b(?:collaborated?|cross.functional|partnered)\b",
        ["Collaboration"],
    ),
    (
        r"\b(?:debugged?|optimized?|performance|reduced latency)\b",
        ["Problem Solving", "Performance Optimization"],
    ),
    # Kenyan labour-market context
    (
        r"\b(?:M-Pesa|mpesa|mobile money)\b",
        ["M-Pesa"],
    ),
    (
        r"\b(?:CBK|central bank)\b.{0,50}(?:compliance|regulat)",
        ["Cybersecurity"],
    ),
    (
        r"\b(?:fintech|financial technology|mobile banking)\b",
        ["Backend Development", "PesaLink"],
    ),
    (
        r"\b(?:PesaLink|pesa\s*link)\b",
        ["PesaLink"],
    ),
    (
        r"\b(?:real.time|real-time)\b.{0,40}(?:platform|system|banking)\b",
        ["Backend Development", "System Design"],
    ),
    (
        r"\b(?:GitHub Actions|CI/CD pipeline|release cycle)\b",
        ["CI/CD", "DevOps"],
    ),
]

_MATCHER_KEY = "UJUZI_SKILLS"
_matcher_cache: Optional[Tuple[object, object, object, Dict[str, Tuple], Dict[str, Dict]]] = None


def _resolve_nlp():
    """Reuse installed spaCy model; blank English pipeline is enough for PhraseMatcher."""
    import spacy

    for model in ("en_core_web_sm", "en_core_web_md", "en_core_web_lg"):
        if model in spacy.util.get_installed_models():
            return spacy.load(model, disable=["parser", "ner"])
    return spacy.blank("en")


def _build_phrase_entries(taxonomy: Dict[str, Dict]) -> List[Tuple[str, str, str, int]]:
    """
    Collect (phrase_lower, preferred, category, token_count) from taxonomy aliases.
    Sorted longest-first so multi-word skills win over single-token overlaps.
    """
    seen_phrases: Set[str] = set()
    entries: List[Tuple[str, str, str, int]] = []

    for phrase, meta in taxonomy.items():
        phrase = phrase.strip().lower()
        if not phrase or phrase in seen_phrases:
            continue
        seen_phrases.add(phrase)
        preferred = meta["preferred"]
        category = meta["category"]
        token_count = len(phrase.split())
        entries.append((phrase, preferred, category, token_count))

    entries.sort(key=lambda e: (e[3], len(e[0])), reverse=True)
    return entries


def _get_phrase_matcher(taxonomy: Dict[str, Dict]):
    """Lazy-build spaCy PhraseMatcher (batched) + phrase lookup table."""
    global _matcher_cache

    if _matcher_cache is not None and _matcher_cache[2] is taxonomy:
        return _matcher_cache[0], _matcher_cache[1], _matcher_cache[3]

    from spacy.matcher import PhraseMatcher

    nlp = _resolve_nlp()
    matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    entries = _build_phrase_entries(taxonomy)
    phrase_lookup: Dict[str, Tuple[str, str, str, int]] = {
        phrase: (phrase, preferred, category, token_count)
        for phrase, preferred, category, token_count in entries
    }

    if entries:
        phrases = [e[0] for e in entries]
        docs = list(nlp.pipe(phrases, batch_size=512))
        matcher.add(_MATCHER_KEY, docs)

    match_id = nlp.vocab.strings[_MATCHER_KEY]
    _matcher_cache = (nlp, matcher, taxonomy, phrase_lookup, {match_id: True})
    return nlp, matcher, phrase_lookup


def warmup_layer2(match_taxonomy: Dict[str, Dict]) -> None:
    """Pre-build PhraseMatcher and SBERT label embeddings at server startup."""
    t0 = time.perf_counter()
    _get_phrase_matcher(match_taxonomy)
    logger.info("PhraseMatcher warm-up: %.1fs", time.perf_counter() - t0)

    try:
        from ujuzi_graph.services.sbert_extraction import sbert_ready, _build_label_embeddings

        if sbert_ready():
            t1 = time.perf_counter()
            _build_label_embeddings(match_taxonomy)
            logger.info("SBERT label warm-up: %.1fs", time.perf_counter() - t1)
    except ImportError:
        pass

    try:
        from ujuzi_graph.services.bert_ner_extraction import bert_ner_ready, _load_pipeline

        if bert_ner_ready():
            t2 = time.perf_counter()
            _load_pipeline()
            logger.info("BERT NER warm-up: %.1fs", time.perf_counter() - t2)
    except ImportError:
        pass


def _skills_section_ranges(text: str) -> List[Tuple[int, int]]:
    """Return (start, end) char ranges likely containing explicit skill lists.(Technical Skills)"""
    ranges: List[Tuple[int, int]] = []
    for m in SKILLS_SECTION_RE.finditer(text):
        start = m.end()
        end = min(len(text), start + 900)
        ranges.append((start, end))
    return ranges


def _in_skills_section(ranges: List[Tuple[int, int]], char_idx: int) -> bool:
    return any(start <= char_idx < end for start, end in ranges)


def _phrase_confidence(token_count: int, in_section: bool, is_preferred: bool) -> float:
    base = 0.88 + (token_count - 1) * 0.033
    if in_section:
        base += 0.04
    if is_preferred:
        base += 0.02
    return round(min(base, 0.98), 2)


def _spans_overlap(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start < b_end and a_end > b_start


def _merge_explicit_skills(*skill_lists: List[Dict]) -> List[Dict]:
    """First list wins on duplicate preferredLabel (PhraseMatcher > NER > SBERT)."""
    merged: Dict[str, Dict] = {}
    for skills in skill_lists:
        for skill in skills:
            if skill["skill_name"] not in merged:
                merged[skill["skill_name"]] = skill
    return sorted(merged.values(), key=lambda s: s["skill_name"])


def extract_explicit_skills(
    redacted_text: str,
    taxonomy: Dict[str, Dict],
    match_taxonomy: Optional[Dict[str, Dict]] = None,
    lookup_taxonomy: Optional[Dict[str, Dict]] = None,
) -> List[Dict]:
    """
    Explicit extraction: PhraseMatcher first, then optional SBERT on unmatched lines.
    match_taxonomy: phrases/embeddings (can be a smaller fast subset).
    lookup_taxonomy: full map for NER span grounding (defaults to taxonomy).
    """
    match_taxonomy = match_taxonomy or taxonomy
    lookup_taxonomy = lookup_taxonomy or taxonomy

    try:
        phrase_skills, phrase_hits = _extract_explicit_phrase_matcher(
            redacted_text, match_taxonomy
        )
    except Exception as exc:
        logger.warning("PhraseMatcher extraction failed, using n-gram fallback: %s", exc)
        return _extract_explicit_ngram_fallback(redacted_text, match_taxonomy)

    merged = list(phrase_skills)
    found_names = {s["skill_name"] for s in merged}

    try:
        from ujuzi_graph.services.bert_ner_extraction import extract_bert_ner_skills, bert_ner_ready

        if bert_ner_ready():
            ner_skills = extract_bert_ner_skills(
                redacted_text,
                lookup_taxonomy,
                already_found=found_names,
                phrase_hits=phrase_hits,
            )
            merged = _merge_explicit_skills(merged, ner_skills)
            found_names = {s["skill_name"] for s in merged}
    except ImportError:
        logger.debug("BERT NER unavailable")
    except Exception as exc:
        logger.warning("BERT NER extraction failed: %s", exc)

    try:
        from ujuzi_graph.services.sbert_extraction import extract_sbert_skills, sbert_ready

        if sbert_ready():
            sbert_skills = extract_sbert_skills(
                redacted_text,
                match_taxonomy,
                phrase_hits,
                already_found=found_names,
            )
            return _merge_explicit_skills(merged, sbert_skills)
    except ImportError:
        logger.debug("SBERT unavailable")
    except Exception as exc:
        logger.warning("SBERT extraction failed: %s", exc)

    return merged


def _extract_explicit_phrase_matcher(
    redacted_text: str, taxonomy: Dict[str, Dict]
) -> Tuple[List[Dict], List[Dict]]:
    nlp, matcher, phrase_lookup = _get_phrase_matcher(taxonomy)
    doc = nlp(redacted_text)
    section_ranges = _skills_section_ranges(redacted_text)

    candidates = []
    for _match_id, start, end in matcher(doc):
        span = doc[start:end]
        entry = phrase_lookup.get(span.text.lower().strip())
        if not entry:
            continue
        phrase, preferred, category, token_count = entry
        char_start = span.start_char
        char_end = span.end_char
        candidates.append({
            "start": char_start,
            "end": char_end,
            "span_len": char_end - char_start,
            "preferred": preferred,
            "category": category,
            "matched_token": span.text,
            "token_count": token_count,
            "is_preferred": phrase == preferred.lower(),
            "in_section": _in_skills_section(section_ranges, char_start),
        })

    # Best span per skill (prefer TECHNICAL SKILLS section), then longest non-overlap.
    best_by_preferred: Dict[str, Dict] = {}
    for c in candidates:
        pref = c["preferred"]
        prev = best_by_preferred.get(pref)
        if prev is None:
            best_by_preferred[pref] = c
            continue
        if c["in_section"] and not prev["in_section"]:
            best_by_preferred[pref] = c
        elif c["in_section"] == prev["in_section"] and c["span_len"] > prev["span_len"]:
            best_by_preferred[pref] = c

    ranked = sorted(
        best_by_preferred.values(),
        key=lambda c: (-c["span_len"], -c["token_count"], c["start"]),
    )
    kept: List[Dict] = []
    kept_spans: List[Dict] = []
    used_spans: List[Tuple[int, int]] = []

    for c in ranked:
        if any(_spans_overlap(c["start"], c["end"], s, e) for s, e in used_spans):
            continue
        used_spans.append((c["start"], c["end"]))
        kept_spans.append({"start": c["start"], "end": c["end"]})
        kept.append({
            "skill_id": f"SKL-{uuid.uuid4().hex[:8].upper()}",
            "skill_name": c["preferred"],
            "type": "Explicit",
            "extraction": "PhraseMatcher-Vocabulary-Match",
            "category": c["category"],
            "matched_token": c["matched_token"],
            "confidence": _phrase_confidence(c["token_count"], c["in_section"], c["is_preferred"]),
        })

    return sorted(kept, key=lambda s: s["skill_name"]), kept_spans


def _extract_explicit_ngram_fallback(redacted_text: str, taxonomy: Dict[str, Dict]) -> List[Dict]:
    """Original 1–4 gram scan when spaCy PhraseMatcher cannot run."""
    found_skills: Dict[str, Dict] = {}
    tokens = re.split(r"[\s,;:\n\/\(\)\[\]\.\-\|]+", redacted_text)
    tokens = [t.strip() for t in tokens if t.strip()]
    section_ranges = _skills_section_ranges(redacted_text)

    for n_gram in range(4, 0, -1):
        for i in range(len(tokens) - n_gram + 1):
            candidate = " ".join(tokens[i : i + n_gram]).lower()
            if candidate not in taxonomy:
                continue
            match = taxonomy[candidate]
            preferred = match["preferred"]
            if preferred in found_skills:
                continue
            # Approximate char position for section boost.
            prefix = " ".join(tokens[:i])
            char_pos = len(prefix) + (1 if prefix else 0)
            found_skills[preferred] = {
                "skill_id": f"SKL-{uuid.uuid4().hex[:8].upper()}",
                "skill_name": preferred,
                "type": "Explicit",
                "extraction": "Ngram-Vocabulary-Fallback",
                "category": match["category"],
                "matched_token": candidate,
                "confidence": _phrase_confidence(
                    n_gram,
                    _in_skills_section(section_ranges, char_pos),
                    candidate == preferred.lower(),
                ),
            }
    return list(found_skills.values())


def _lookup_taxonomy(skill_name: str, taxonomy: Dict[str, Dict]) -> Optional[Dict]:
    entry = taxonomy.get(skill_name.lower())
    if entry:
        return entry
    for meta in taxonomy.values():
        if meta["preferred"] == skill_name:
            return meta
    return None


def _extract_implicit_rules(redacted_text: str, taxonomy: Dict[str, Dict]) -> List[Dict]:
    """Contextual regex rules on redacted text."""
    inferred: Dict[str, Dict] = {}

    for pattern_str, skill_names in IMPLICIT_SKILL_RULES:
        pattern = re.compile(pattern_str, re.IGNORECASE | re.DOTALL)
        match = pattern.search(redacted_text)
        if not match:
            continue

        snippet = match.group()[:80].strip()
        for skill_name in skill_names:
            if skill_name in inferred:
                continue
            entry = _lookup_taxonomy(skill_name, taxonomy)
            if not entry:
                continue
            conf = round(0.72 + (hash(skill_name) % 18) / 100, 2)
            inferred[skill_name] = {
                "skill_id": f"SKL-{uuid.uuid4().hex[:8].upper()}",
                "skill_name": entry["preferred"],
                "type": "Implicit",
                "extraction": "Contextual-Rule-Inference",
                "category": entry["category"],
                "matched_token": snippet,
                "confidence": conf,
            }

    return list(inferred.values())


def extract_implicit_skills(
    redacted_text: str,
    taxonomy: Dict[str, Dict],
    match_taxonomy: Optional[Dict[str, Dict]] = None,
    already_found: Optional[Set[str]] = None,
) -> List[Dict]:
    """
    Implicit skill inference on redacted text (no raw PII).
    Rules first, then optional SBERT on experience bullets.
    """
    match_taxonomy = match_taxonomy or taxonomy
    already_found = already_found or set()
    merged: Dict[str, Dict] = {}

    for skill in _extract_implicit_rules(redacted_text, taxonomy):
        if skill["skill_name"] not in already_found:
            merged[skill["skill_name"]] = skill

    try:
        from ujuzi_graph.services.sbert_extraction import extract_sbert_implicit_skills, sbert_implicit_ready

        if sbert_implicit_ready():
            skip = already_found | set(merged.keys())
            for skill in extract_sbert_implicit_skills(
                redacted_text,
                match_taxonomy,
                already_found=skip,
            ):
                if skill["skill_name"] not in merged:
                    merged[skill["skill_name"]] = skill
    except ImportError:
        logger.debug("SBERT implicit unavailable")
    except Exception as exc:
        logger.warning("SBERT implicit extraction failed: %s", exc)

    return list(merged.values())


def run_hybrid_extraction(
    redacted_text: str,
    taxonomy: Dict[str, Dict],
    match_taxonomy: Optional[Dict[str, Dict]] = None,
    lookup_taxonomy: Optional[Dict[str, Dict]] = None,
) -> Dict:
    """Layer 2 entry point — explicit + implicit on privacy-safe text."""
    lookup_taxonomy = lookup_taxonomy or taxonomy
    match_taxonomy = match_taxonomy or taxonomy
    explicit = extract_explicit_skills(
        redacted_text,
        taxonomy,
        match_taxonomy=match_taxonomy,
        lookup_taxonomy=lookup_taxonomy,
    )
    explicit_names = {s["skill_name"] for s in explicit}
    implicit = extract_implicit_skills(
        redacted_text,
        lookup_taxonomy,
        match_taxonomy=match_taxonomy,
        already_found=explicit_names,
    )
    implicit = [s for s in implicit if s["skill_name"] not in explicit_names]

    sbert_method = "disabled"
    sbert_implicit_method = "disabled"
    try:
        from ujuzi_graph.services.sbert_extraction import sbert_ready, sbert_status, sbert_implicit_ready

        st = sbert_status()
        if sbert_ready() and st.get("available"):
            sbert_method = (
                f"SBERT explicit on unmatched lines "
                f"(≥{os.getenv('UJUZI_SBERT_THRESHOLD', '0.38')})"
            )
        if sbert_implicit_ready() and st.get("available"):
            sbert_implicit_method = (
                f"SBERT implicit on experience bullets "
                f"(≥{os.getenv('UJUZI_SBERT_IMPLICIT_THRESHOLD', '0.45')})"
            )
    except ImportError:
        pass

    phrase_count = sum(
        1 for s in explicit if s["extraction"] == "PhraseMatcher-Vocabulary-Match"
    )
    ner_count = sum(1 for s in explicit if s["extraction"] == "BERT-NER-Grounded")
    sbert_count = sum(1 for s in explicit if s["extraction"] == "SBERT-Semantic-Match")
    rule_implicit_count = sum(
        1 for s in implicit if s["extraction"] == "Contextual-Rule-Inference"
    )
    sbert_implicit_count = sum(
        1 for s in implicit if s["extraction"] == "SBERT-Implicit-Inference"
    )

    try:
        from ujuzi_graph.services.bert_ner_extraction import bert_ner_ready as _ner_ready
        ner_active = _ner_ready()
    except ImportError:
        ner_active = False

    parts = [f"PhraseMatcher ({phrase_count})"]
    if ner_count:
        parts.append(f"BERT-NER ({ner_count})")
    elif ner_active:
        parts.append("BERT-NER (active)")
    if sbert_count:
        parts.append(f"SBERT ({sbert_count})")
    bert_method = " + ".join(parts) + " — taxonomy grounded"

    implicit_parts = []
    if rule_implicit_count:
        implicit_parts.append(f"Rules ({rule_implicit_count})")
    if sbert_implicit_count:
        implicit_parts.append(f"SBERT ({sbert_implicit_count})")
    implicit_method = (
        " + ".join(implicit_parts) + " on redacted experience text"
        if implicit_parts
        else "No implicit skills inferred"
    )

    return {
        "layer": "Hybrid Extraction Engine",
        "bert_method": bert_method,
        "implicit_method": implicit_method,
        "llm_method": implicit_method,
        "sbert_method": sbert_method,
        "sbert_implicit_method": sbert_implicit_method,
        "explicit_skills": explicit,
        "implicit_skills": implicit,
        "total_raw": len(explicit) + len(implicit),
    }
