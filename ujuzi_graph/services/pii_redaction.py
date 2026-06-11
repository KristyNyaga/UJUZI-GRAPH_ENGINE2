"""
Layer 1 — Microsoft Presidio + spaCy PII Redaction
Kenya DPA 2019 compliant redaction with custom Kenyan recognizers.

Setup (run once after pip install):
    python -m spacy download en_core_web_sm
    # or for better PERSON detection:
    python -m spacy download en_core_web_lg

Disable Presidio (use regex fallback):
    set UJUZI_USE_PRESIDIO=false
"""

from __future__ import annotations

import csv
import logging
import os
import re
from typing import Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)

# spaCy model: sm = fast, lg = better PERSON/LOCATION detection
SPACY_MODEL = os.getenv("UJUZI_SPACY_MODEL", "en_core_web_sm")
from ujuzi_graph.config import BLANK_SPACY_MODEL_DIR, MASTER_SKILLS_DICTIONARY

BLANK_MODEL_DIR = str(BLANK_SPACY_MODEL_DIR)

_analyzer = None
_anonymizer = None
_init_error: Optional[str] = None
_active_model: Optional[str] = None

# Presidio entity type → UjuziGraph redaction tag (frontend expects these chips)
ENTITY_TAG_MAP: Dict[str, str] = {
    "EMAIL_ADDRESS": "[REDACTED_EMAIL]",
    "PHONE_NUMBER": "[REDACTED_PHONE]",
    "KENYAN_PHONE": "[REDACTED_PHONE]",
    "PERSON": "[REDACTED_NAME]",
    "ORG": "[REDACTED_ORG]",
    "KRA_PIN": "[REDACTED_KRA_PIN]",
    "PASSPORT": "[REDACTED_PASSPORT]",
    "LINKEDIN": "[REDACTED_LINKEDIN]",
    "GITHUB": "[REDACTED_GITHUB]",
    "URL": "[REDACTED_URL]",
    "DOB": "[REDACTED_DOB]",
    "LOCATION": "[REDACTED_LOCATION]",
    "KENYAN_LOCATION": "[REDACTED_LOCATION]",
    "GPE": "[REDACTED_LOCATION]",
}

# Higher priority wins when two detectors overlap the same text span.
ENTITY_PRIORITY: Dict[str, int] = {
    "EMAIL_ADDRESS": 100,
    "KENYAN_PHONE": 90,
    "PHONE_NUMBER": 90,
    "KRA_PIN": 85,
    "PERSON": 80,
    "ORG": 78,
    "LINKEDIN": 75,
    "GITHUB": 75,
    "DOB": 70,
    "KENYAN_LOCATION": 65,
    "GPE": 60,
    "LOCATION": 60,
    "PASSPORT": 50,
    "URL": 30,
}

# URL omitted — Presidio's URL detector falsely tags fragments inside email addresses.
ANALYZE_ENTITIES: List[str] = [k for k in ENTITY_TAG_MAP if k != "URL"]

SCORE_THRESHOLD = float(os.getenv("UJUZI_PII_SCORE_THRESHOLD", "0.5"))

KRA_PIN_RE = re.compile(r"^[A-Z]\d{9}[A-Z]$")
REDACTED_MARKER = "[REDACTED_"

KENYAN_PHONE_RE = re.compile(
    r"\b(?:\+254|254|0)[\s\-]?(?:7\d{2}|1\d{2})[\s\-]?\d{3}[\s\-]?\d{3}\b"
)
US_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?1[\s\-.]?)?(?:\(\d{3}\)|\d{3})[\s\-.]?\d{3}[\s\-.]?\d{4}(?!\d)"
)

# Job titles spaCy wrongly tags as PERSON — must stay visible for skill extraction.
JOB_TITLE_RE = re.compile(
    r"(?i)^(?:lead |senior |sr\.? |junior |jr\.? |principal |staff |chief )?"
    r"(?:software|data|devops|backend|frontend|full[\s-]?stack|machine learning|"
    r"cloud|mobile|product|cybersecurity|security|network|qa|test|systems|platform|"
    r"infrastructure|site reliability|sre|database|ml|ai|java/j2ee|java|j2ee|\.net|c#|"
    r"python|ruby|scala|groovy|php|android|ios|web|ui|ux|business|project|"
    r"technical|solution|application|enterprise)\s*"
    r"(?:engineer|developer|architect|scientist|manager|analyst|consultant|specialist|"
    r"programmer|administrator|tester|lead|consultant)$"
)

_ROLE_LINE_RE = re.compile(r"(?i)^\s*role\s*:")

_SKILL_ALLOWLIST: Optional[Set[str]] = None
_ORG_ALIASES: Optional[Set[str]] = None

# Common resume tech terms missing from Master_Skills_Dictionary (Java/enterprise CVs).
_RESUME_TECH_TERMS = {
    "servlets", "servlet", "jsp", "j2ee", "j2se", "jdbc", "jms", "jpa", "jndi", "jta",
    "jstl", "jsf", "ejb", "rmi", "struts", "hibernate", "spring", "maven", "gradle",
    "ant", "junit", "mockito", "log4j", "jenkins", "weblogic", "websphere", "jboss",
    "tomcat", "glassfish", "angularjs", "jquery", "bootstrap", "ajax", "json", "xml",
    "xslt", "xpath", "soap", "wsdl", "jax-rs", "jax-ws", "jaxb", "jira", "splunk",
    "kibana", "logstash", "selenium", "postgresql", "nodejs", "express", "grails",
    "rubyonrails", "intellij", "eclipse", "websphere", "microservices", "nosql",
    "pl/sql", "plsql", "html5", "css3", "typescript", "kubernetes", "docker",
    "hibernate", "mybatis", "ibatis", "camel", "activemq", "redis", "oracle",
    "db2", "sybase", "svn", "cvs", "git", "github", "react", "angular", "vue",
}

# Lines that list tools/skills — avoid redacting tech tokens spaCy mis-tags as LOCATION/PERSON.
_TECH_LINE_RE = re.compile(
    r"(?i)"
    r"(environment\s*:|technical skills|programming languages|tools and framework|"
    r"j2se/j2ee|web technologies|xml technologies|cloud technologies|"
    r"databases\s|web/application servers|build tools|ide\s*/\s*tools|"
    r"testing tools|version control|platforms|methodologies|"
    r"responsibilities\s*:|^\s*environment\s*:|^\s*client\s*:.*role\s*:)"
)

_PII_FIELD_LINE_RE = re.compile(
    r"(?i)^\s*(location|client|role|name|email|phone|address|contact)\s*:"
)

# Name supplement false positives inside company/product phrases.
_NAME_SUPPLEMENT_SKIP_RE = re.compile(
    r"(?i)(well\s+mark\b|blue cross|spring\s+(boot|framework|mvc|security|batch)|"
    r"mark\s+logic|prime\s+mark\b)"
)

# Words that appear inside org names but must not trigger org-only redaction alone.
_GENERIC_ORG_WORDS = frozenset({
    "kenya", "plc", "ltd", "limited", "inc", "corp", "corporation", "bank",
    "africa", "east", "company", "group", "holdings", "services",
})

KENYAN_COUNTIES = [
    "Mombasa", "Kwale", "Kilifi", "Tana River", "Lamu", "Taita-Taveta",
    "Garissa", "Wajir", "Mandera", "Marsabit", "Isiolo", "Meru",
    "Tharaka-Nithi", "Embu", "Kitui", "Machakos", "Makueni", "Nyandarua",
    "Nyeri", "Kirinyaga", "Murang'a", "Kiambu", "Turkana", "West Pokot",
    "Samburu", "Trans Nzoia", "Uasin Gishu", "Elgeyo-Marakwet", "Nandi",
    "Baringo", "Laikipia", "Nakuru", "Narok", "Kajiado", "Kericho", "Bomet",
    "Kakamega", "Vihiga", "Bungoma", "Busia", "Siaya", "Kisumu", "Homa Bay",
    "Migori", "Kisii", "Nyamira", "Nairobi",
]

KENYAN_LOCATIONS = [
    "Nairobi", "Mombasa", "Kisumu", "Nakuru", "Eldoret", "Westlands",
    "Upperhill", "Kilimani", "Karen", "Gigiri", "Runda", "Muthaiga",
    "Ruiru", "Kikuyu", "Ngong", "Lavington", "Parklands", "CBD",
    "Juja", "Thika", "Malindi", "Kitale", "Kenya", "East Africa",
] + KENYAN_COUNTIES


def presidio_available() -> bool:
    """True if Presidio + spaCy model loaded successfully."""
    _ensure_engines()
    return _analyzer is not None and _anonymizer is not None


def presidio_status() -> Dict:
    """Diagnostics for /health or logging."""
    _ensure_engines()
    return {
        "engine": "presidio+spacy" if presidio_available() else "unavailable",
        "spacy_model": _active_model or SPACY_MODEL,
        "requested_model": SPACY_MODEL,
        "using_blank_fallback": _active_model == BLANK_MODEL_DIR,
        "error": _init_error,
    }


""
def _resolve_spacy_model() -> Tuple[str, bool]:
    """
    Pick spaCy model path/name. Uses bundled blank pipeline if en_core_web_sm
    is missing (no download required). Returns (model_ref, is_blank_fallback).
    """
    import spacy

    if SPACY_MODEL in spacy.util.get_installed_models():
        return SPACY_MODEL, False

    if not os.path.isdir(BLANK_MODEL_DIR):
        os.makedirs(BLANK_MODEL_DIR, exist_ok=True)
        spacy.blank("en").to_disk(BLANK_MODEL_DIR)

    return BLANK_MODEL_DIR, True


def _build_custom_recognizers():
    from presidio_analyzer import Pattern, PatternRecognizer

    loc_pattern = r"\b(?:" + "|".join(re.escape(loc) for loc in KENYAN_LOCATIONS) + r")\b"

    return [
        PatternRecognizer(
            supported_entity="KENYAN_PHONE",
            patterns=[
                Pattern(
                    name="kenyan_mobile",
                    regex=r"\b(?:\+254|254|0)[\s\-]?(?:7\d{2}|1\d{2})[\s\-]?\d{3}[\s\-]?\d{3}\b",
                    score=0.95,
                )
            ],
        ),
        PatternRecognizer(
            supported_entity="PHONE_NUMBER",
            patterns=[
                Pattern(
                    name="us_phone",
                    regex=r"(?<!\d)(?:\+?1[\s\-.]?)?(?:\(\d{3}\)|\d{3})[\s\-.]?\d{3}[\s\-.]?\d{4}(?!\d)",
                    score=0.9,
                ),
            ],
        ),
        PatternRecognizer(
            supported_entity="KRA_PIN",
            patterns=[
                Pattern(name="kra_pin", regex=r"\b[A-Z]\d{9}[A-Z]\b", score=0.9)
            ],
        ),
        PatternRecognizer(
            supported_entity="PASSPORT",
            patterns=[
                Pattern(name="passport", regex=r"\b[A-Z]{1,2}\d{6,8}\b", score=0.75)
            ],
        ),
        PatternRecognizer(
            supported_entity="LINKEDIN",
            patterns=[
                Pattern(
                    name="linkedin",
                    regex=r"linkedin\.com/in/[\w\-]+",
                    score=0.9,
                )
            ],
        ),
        PatternRecognizer(
            supported_entity="GITHUB",
            patterns=[
                Pattern(
                    name="github",
                    regex=r"github\.com/[\w\-]+",
                    score=0.9,
                )
            ],
        ),
        PatternRecognizer(
            supported_entity="URL",
            patterns=[
                Pattern(name="http_url", regex=r"https?://[\w\.\-/]+", score=0.85)
            ],
        ),
        PatternRecognizer(
            supported_entity="DOB",
            patterns=[
                Pattern(
                    name="dob_labeled",
                    regex=r"\b(?:DOB|Date of Birth|Born)[:\s]+\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}\b",
                    score=0.9,
                )
            ],
        ),
        PatternRecognizer(
            supported_entity="KENYAN_LOCATION",
            patterns=[
                Pattern(name="kenya_places", regex=loc_pattern, score=0.85)
            ],
        ),
        PatternRecognizer(
            supported_entity="ORG",
            patterns=[
                Pattern(
                    name="company_plc",
                    regex=r"\b[A-Za-z][A-Za-z0-9&'\-\.]+\s+PLC\b",
                    score=0.88,
                ),
                Pattern(
                    name="company_bank_kenya",
                    regex=r"\b[A-Za-z][A-Za-z0-9&'\-\.]+\s+Bank\s+Kenya\b",
                    score=0.9,
                ),
                Pattern(
                    name="company_bank",
                    regex=r"\b[A-Za-z][A-Za-z0-9&'\-\.]+\s+Bank\b",
                    score=0.85,
                ),
                Pattern(
                    name="company_kenya",
                    regex=r"\b[A-Z][A-Za-z0-9&'\-\.]+\s+Kenya\b",
                    score=0.82,
                ),
            ],
        ),
    ]


def _ensure_engines() -> None:
    "ne-time init: AnalyzerEngine + AnonymizerEngine + custom recognizers"
    global _analyzer, _anonymizer, _init_error, _active_model

    if _analyzer is not None:
        return

    try:
        from presidio_analyzer import AnalyzerEngine
        from presidio_analyzer.nlp_engine import NlpEngineProvider
        from presidio_anonymizer import AnonymizerEngine

        model_ref, is_blank = _resolve_spacy_model()
        _active_model = model_ref

        configuration = {
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": model_ref}],
        }
        provider = NlpEngineProvider(nlp_configuration=configuration)
        nlp_engine = provider.create_engine()

        analyzer = AnalyzerEngine(nlp_engine=nlp_engine, supported_languages=["en"])
        for recognizer in _build_custom_recognizers():
            analyzer.registry.add_recognizer(recognizer)

        _analyzer = analyzer
        _anonymizer = AnonymizerEngine()
        _init_error = None

        if is_blank:
            logger.warning(
                "Presidio using blank spaCy fallback at %s. "
                "For full PERSON/LOCATION NER install: python -m spacy download %s",
                BLANK_MODEL_DIR,
                SPACY_MODEL,
            )
        else:
            logger.info("Presidio PII engine ready (spaCy: %s)", model_ref)

    except Exception as exc:
        _init_error = str(exc)
        _active_model = None
        logger.warning("Presidio unavailable, use regex fallback: %s", exc)


def _get_skill_allowlist() -> Set[str]:
    """Taxonomy labels + alt labels — never redact these as PERSON/LOCATION."""
    global _SKILL_ALLOWLIST
    if _SKILL_ALLOWLIST is not None:
        return _SKILL_ALLOWLIST

    allowlist: Set[str] = set(_RESUME_TECH_TERMS)
    csv_path = str(MASTER_SKILLS_DICTIONARY)
    if os.path.exists(csv_path):
        with open(csv_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                preferred = row.get("preferredLabel", "").strip()
                if preferred:
                    allowlist.add(preferred.lower())
                for alt in row.get("altLabels", "").split("|"):
                    alt = alt.strip()
                    if alt:
                        allowlist.add(alt.lower())

    try:
        from ujuzi_graph.taxonomy.loader import TAXONOMY

        allowlist.update(k.lower() for k in TAXONOMY if k)
    except ImportError:
        pass

    allowlist.update({
        "docker", "django", "git", "microservices", "kubernetes", "terraform",
        "python", "javascript", "typescript", "react", "flutter", "fastapi",
        "postgresql", "mongodb", "redis", "elasticsearch", "firebase",
        "aws", "gcp", "linux", "graphql", "ci/cd", "nlp", "php", "mysql",
        "agile", "scrum", "rest api", "machine learning", "deep learning",
    })
    _SKILL_ALLOWLIST = allowlist
    return allowlist


def _span_line(text: str, start: int, end: int) -> Tuple[str, int]:
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    if line_end == -1:
        line_end = len(text)
    return text[line_start:line_end], line_start


def _is_technical_list_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if _TECH_LINE_RE.search(stripped):
        return True
    if _PII_FIELD_LINE_RE.match(stripped):
        return False
    # Comma- or tab-heavy short lines (typical skill inventory rows).
    if stripped.count(",") >= 2 and len(stripped) < 600:
        return True
    if "\t" in stripped and stripped.count("\t") >= 2:
        return True
    return False


def _looks_like_technology_term(word: str, allowlist: Set[str]) -> bool:
    token = word.strip()
    if not token or " " in token:
        return False
    low = token.lower()
    if low in allowlist:
        return True
    if token.isupper() and 2 <= len(token) <= 12:
        return True
    if re.match(r"^[A-Z][a-z0-9]*([A-Z][a-z0-9]*)+$", token):
        return True
    if re.match(r"^[A-Za-z0-9][A-Za-z0-9.+#/\-]*$", token) and any(ch.isdigit() for ch in token):
        return True
    # Capitalized tech nouns on skill lines (Servlets, Hibernate, Log4j).
    if re.match(r"^[A-Z][A-Za-z0-9.\-/]{2,}$", token):
        return True
    return False


def _should_protect_skill_span(text: str, entity_type: str, start: int, end: int) -> bool:
    """Keep Layer-2 vocabulary visible when NER mis-tags skills as PII."""
    if entity_type not in ("PERSON", "LOCATION", "GPE", "KENYAN_LOCATION"):
        return False

    allowlist = _get_skill_allowlist()
    original = text[start:end].strip()
    low = original.lower()

    if low in allowlist:
        return True

    line, _ = _span_line(text, start, end)
    if _is_pii_field_line(line):
        return False
    if _is_technical_list_line(line) and _looks_like_technology_term(original, allowlist):
        return True
    return False


def _is_pii_field_line(line: str) -> bool:
    return bool(_PII_FIELD_LINE_RE.match(line.strip()))


def _is_job_title(text: str) -> bool:
    return bool(JOB_TITLE_RE.match(text.strip()))


def _build_org_aliases(orgs: Optional[List[str]]) -> Set[str]:
    """Full org names + distinctive prefixes (Safaricom, Andela, Equity Bank…)."""
    global _ORG_ALIASES
    if orgs is None:
        return _ORG_ALIASES or set()

    aliases: Set[str] = set()
    for org in orgs:
        org = org.strip()
        if not org:
            continue
        low = org.lower()
        aliases.add(low)
        words = low.split()
        if len(words) >= 2:
            aliases.add(" ".join(words[:2]))
        if words and words[0] not in _GENERIC_ORG_WORDS:
            aliases.add(words[0])

    _ORG_ALIASES = aliases
    return aliases


def _inject_org_results(text: str, results, orgs: Optional[List[str]]) -> list:
    """Seed-list employers Presidio/spaCy often miss (Equity Bank, Safaricom…)."""
    if not orgs:
        return list(results)

    from presidio_analyzer import RecognizerResult

    injected = list(results)
    for org in sorted({o.strip() for o in orgs if o.strip()}, key=len, reverse=True):
        pattern = re.compile(
            r"\b" + r"\s+".join(re.escape(w) for w in org.split()) + r"\b",
            re.IGNORECASE,
        )
        for m in pattern.finditer(text):
            injected.append(
                RecognizerResult(
                    entity_type="ORG",
                    start=m.start(),
                    end=m.end(),
                    score=0.92,
                )
            )
    return injected


def _filter_false_positives(results, text: str, orgs: Optional[List[str]] = None) -> list:
    """
    Drop NER hits on skills and job titles (e.g. Django→PERSON, Git→LOCATION).
    Keeps real PII; protects vocabulary needed by Layer 2 explicit extraction.
    """
    allowlist = _get_skill_allowlist()
    org_aliases = _build_org_aliases(orgs)
    filtered = []
    for r in results:
        original = text[r.start : r.end].strip()
        low = original.lower()

        if r.entity_type in ("PERSON", "LOCATION", "GPE") and low in allowlist:
            continue
        if _should_protect_skill_span(text, r.entity_type, r.start, r.end):
            continue
        if r.entity_type == "PERSON" and _is_job_title(original):
            continue
        line, _ = _span_line(text, r.start, r.end)
        if r.entity_type == "PERSON" and _ROLE_LINE_RE.match(line):
            continue
        # Employer names spaCy tags as LOCATION (e.g. Andela) — ORG pass handles these.
        if r.entity_type in ("LOCATION", "GPE", "KENYAN_LOCATION") and low in org_aliases:
            continue
        # Single-token LOCATION/GPE that is a known skill (spaCy false positives).
        if r.entity_type in ("LOCATION", "GPE") and low in allowlist:
            continue

        filtered.append(r)
    return filtered


def _entity_priority(entity_type: str) -> int:
    return ENTITY_PRIORITY.get(entity_type, 40)


def _spans_overlap(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start < b_end and a_end > b_start


def _dedupe_results(results) -> list:
    """
    Remove overlapping detections — keep highest-priority, then highest-score,
    then longest span. Reduces over-redaction (e.g. email + URL on same text).
    """
    ranked = sorted(
        results,
        key=lambda r: (-_entity_priority(r.entity_type), -r.score, -(r.end - r.start)),
    )
    kept = []
    for r in ranked:
        if any(_spans_overlap(r.start, r.end, k.start, k.end) for k in kept):
            continue
        kept.append(r)
    return sorted(kept, key=lambda r: r.start)


def _build_operators():
    from presidio_anonymizer.entities import OperatorConfig

    operators = {}
    for entity, tag in ENTITY_TAG_MAP.items():
        operators[entity] = OperatorConfig("replace", {"new_value": tag})
    operators["DEFAULT"] = OperatorConfig("replace", {"new_value": "[REDACTED_PII]"})
    return operators


def _results_to_pii_log(text: str, results) -> List[Dict]:
    """Convert Presidio analyzer results to UjuziGraph pii_log format."""
    log: List[Dict] = []
    for r in sorted(results, key=lambda x: x.start):
        original = text[r.start : r.end]
        tag = ENTITY_TAG_MAP.get(r.entity_type, "[REDACTED_PII]")
        log.append({"original": original, "tag": tag, "entity_type": r.entity_type, "score": r.score})
    return log


def _should_skip_name_supplement(text: str, m: re.Match, matched: str, allowlist: Set[str]) -> bool:
    if matched.lower() in allowlist:
        return True
    window = text[max(0, m.start() - 12) : m.end() + 12]
    if REDACTED_MARKER in window:
        return True
    if KRA_PIN_RE.match(matched):
        return True
    line, _ = _span_line(text, m.start(), m.end())
    if _is_technical_list_line(line):
        return True
    context = text[max(0, m.start() - 24) : m.end() + 24]
    if _NAME_SUPPLEMENT_SKIP_RE.search(context):
        return True
    return False


def _supplement_kenyan_names(text: str, pii_log: List[Dict], names: List[str]) -> Tuple[str, List[Dict]]:
    """Second pass: seed-list names Presidio/spaCy often miss (Kenyan surnames)."""
    redacted = text
    already_logged = {(e["original"].lower(), e.get("tag")) for e in pii_log}

    allowlist = _get_skill_allowlist()
    for name in names:
        if name.lower() in allowlist:
            continue
        pattern = re.compile(r"\b" + re.escape(name) + r"\b", re.IGNORECASE)
        matches = list(pattern.finditer(redacted))
        for m in reversed(matches):
            matched = m.group()
            if _should_skip_name_supplement(redacted, m, matched, allowlist):
                continue
            key = (matched.lower(), "[REDACTED_NAME]")
            if key in already_logged:
                continue
            already_logged.add(key)
            pii_log.append({
                "original": matched,
                "tag": "[REDACTED_NAME]",
                "entity_type": "KENYAN_NAME_SEED",
                "score": 0.8,
            })
            redacted = redacted[: m.start()] + "[REDACTED_NAME]" + redacted[m.end() :]
    return redacted, pii_log


def _supplement_phones(text: str, pii_log: List[Dict]) -> Tuple[str, List[Dict]]:
    """Regex pass for phone formats Presidio scores below threshold."""
    redacted = text
    already_logged = {(e["original"], e.get("tag")) for e in pii_log}

    for pattern in (KENYAN_PHONE_RE, US_PHONE_RE):
        for m in reversed(list(pattern.finditer(redacted))):
            matched = m.group()
            window = redacted[max(0, m.start() - 8) : m.end() + 8]
            if REDACTED_MARKER in window:
                continue
            key = (matched, "[REDACTED_PHONE]")
            if key in already_logged:
                continue
            already_logged.add(key)
            pii_log.append({
                "original": matched,
                "tag": "[REDACTED_PHONE]",
                "entity_type": "PHONE_SUPPLEMENT",
                "score": 0.95,
            })
            redacted = redacted[: m.start()] + "[REDACTED_PHONE]" + redacted[m.end() :]
    return redacted, pii_log


def redact_pii_presidio(
    text: str,
    kenyan_names: Optional[List[str]] = None,
    kenyan_orgs: Optional[List[str]] = None,
) -> Tuple[str, List[Dict], str]:
    """
    Redact PII using Microsoft Presidio + spaCy + Kenyan custom recognizers.

    Returns:
        (redacted_text, pii_log, engine_label)
    """
    _ensure_engines()
    if _analyzer is None or _anonymizer is None:
        raise RuntimeError(_init_error or "Presidio engines not initialized")

    results = _analyzer.analyze(
        text=text,
        language="en",
        entities=ANALYZE_ENTITIES,
        score_threshold=SCORE_THRESHOLD,
    )
    results = _inject_org_results(text, results, kenyan_orgs)
    results = _filter_false_positives(results, text, kenyan_orgs)
    results = _dedupe_results(results)

    pii_log = _results_to_pii_log(text, results)

    anonymized = _anonymizer.anonymize(
        text=text,
        analyzer_results=results,
        operators=_build_operators(),
    )
    redacted = anonymized.text

    redacted, pii_log = _supplement_phones(redacted, pii_log)

    if kenyan_names:
        redacted, pii_log = _supplement_kenyan_names(redacted, pii_log, kenyan_names)

    label = f"presidio+spacy ({_active_model or SPACY_MODEL})"
    if _active_model == BLANK_MODEL_DIR:
        label += " [blank-fallback]"
    return redacted, pii_log, label
