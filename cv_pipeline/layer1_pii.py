"""Layer 1 — PII redaction (Presidio + spaCy, or regex fallback)."""
from __future__ import annotations

import re
from typing import Dict, List, Tuple

from cv_pipeline.constants import (
    DOB_PATTERN,
    EMAIL_PATTERN,
    GITHUB_PATTERN,
    KENYAN_NAMES,
    KENYAN_ORGS,
    KENYAN_PHONE_PATTERN,
    KRA_PIN_PATTERN,
    LINKEDIN_PATTERN,
    LOCATION_PATTERN,
    PASSPORT_PATTERN,
    US_PHONE_PATTERN,
    WEBSITE_PATTERN,
)
import os


def redact_pii_regex(text: str) -> Tuple[str, List[Dict]]:
    """Regex + Kenyan name/org seed lists when Presidio is unavailable."""
    redacted = text
    pii_log: List[Dict] = []

    def do_redact(pattern, tag, text_in):
        matches = []
        for m in pattern.finditer(text_in):
            matches.append({"original": m.group(), "tag": tag})
        return pattern.sub(tag, text_in), matches

    steps = [
        (EMAIL_PATTERN, "[REDACTED_EMAIL]"),
        (KENYAN_PHONE_PATTERN, "[REDACTED_PHONE]"),
        (US_PHONE_PATTERN, "[REDACTED_PHONE]"),
        (KRA_PIN_PATTERN, "[REDACTED_KRA_PIN]"),
        (PASSPORT_PATTERN, "[REDACTED_PASSPORT]"),
        (LINKEDIN_PATTERN, "[REDACTED_LINKEDIN]"),
        (GITHUB_PATTERN, "[REDACTED_GITHUB]"),
        (WEBSITE_PATTERN, "[REDACTED_URL]"),
        (DOB_PATTERN, "[REDACTED_DOB]"),
        (LOCATION_PATTERN, "[REDACTED_LOCATION]"),
    ]
    for pattern, tag in steps:
        redacted, matches = do_redact(pattern, tag, redacted)
        pii_log.extend(matches)

    for org in sorted(KENYAN_ORGS, key=len, reverse=True):
        org_pattern = re.compile(
            r"\b" + r"\s+".join(re.escape(w) for w in org.split()) + r"\b",
            re.IGNORECASE,
        )
        for m in org_pattern.finditer(redacted):
            pii_log.append({"original": m.group(), "tag": "[REDACTED_ORG]"})
        redacted = org_pattern.sub("[REDACTED_ORG]", redacted)

    for name in KENYAN_NAMES:
        name_pattern = re.compile(r"\b" + re.escape(name) + r"\b", re.IGNORECASE)
        for m in name_pattern.finditer(redacted):
            pii_log.append({"original": m.group(), "tag": "[REDACTED_NAME]"})
        redacted = name_pattern.sub("[REDACTED_NAME]", redacted)

    return redacted, pii_log


def redact_pii(text: str) -> Tuple[str, List[Dict], str]:
    """
    Layer 1 entry point (Kenya DPA 2019).
    Returns (redacted_text, pii_log, engine_label).
    """
    use_presidio = os.getenv("UJUZI_USE_PRESIDIO", "true").lower() not in ("0", "false", "no")
    try:
        from django.conf import settings as dj_settings

        use_presidio = getattr(dj_settings, "USE_PRESIDIO", use_presidio)
    except Exception:
        pass
    if use_presidio:
        try:
            from ujuzi_graph.services.pii_redaction import presidio_available, redact_pii_presidio

            if presidio_available():
                return redact_pii_presidio(
                    text,
                    kenyan_names=KENYAN_NAMES,
                    kenyan_orgs=KENYAN_ORGS,
                )
        except ImportError:
            pass
        except Exception as exc:
            print(f"[WARN] Presidio redaction failed, using regex fallback: {exc}")

    redacted, pii_log = redact_pii_regex(text)
    return redacted, pii_log, "regex-fallback"
