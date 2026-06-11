"""
Build Master_Skills_Dictionary.csv from ESCO v1.2.1 collections + local extensions.

Sources:
  - data/esco_data/digitalSkillsCollection_en.csv   (tech / computer)
  - data/esco_data/transversalSkillsCollection_en.csv (soft / transversal)
  - ujuzi_local: Kenyan fintech + common CV tech terms missing from ESCO
  - ujuzi_bridge: short CV-friendly labels linked to an ESCO conceptUri

Run: py -3.9 scripts/build_master_skills_dictionary.py
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ujuzi_graph.config import (  # noqa: E402
    ESCO_DIR,
    LEGACY_SKILLS_PROTOTYPE,
    MASTER_SKILLS_DICTIONARY,
)

OUT = MASTER_SKILLS_DICTIONARY
LEGACY = LEGACY_SKILLS_PROTOTYPE

ESCO_FILES = (
    "digitalSkillsCollection_en.csv",
    "transversalSkillsCollection_en.csv",
)

FIELDNAMES = [
    "preferredLabel",
    "altLabels",
    "category",
    "esco_uri",
    "source",
    "skill_type",
    "reuse_level",
    "close_match_esco_uri",
    "close_match_label",
    "close_match_score",
]

# Short label -> ESCO preferredLabel (must exist in merged ESCO rows)
BRIDGE_TARGETS: List[Tuple[str, str, str]] = [
    # (short preferredLabel, ESCO preferredLabel, extra altLabels for bridge row)
    ("Python", "Python (computer programming)", "Python3|py|Python programming"),
    ("Leadership", "lead others", "team leadership|leading teams"),
    ("Team Management", "lead others", "managing teams|team lead|supervising engineers"),
    ("Mentorship", "advise others", "coaching|mentoring junior developers|knowledge transfer"),
    ("Agile", "ICT project management methodologies", "Agile methodology|sprint planning|Kanban"),
    ("Scrum", "ICT project management methodologies", "Scrum methodology|Scrum master|retrospective"),
    ("Git", "tools for software configuration management", "GitHub|GitLab|version control|source control"),
    ("Machine Learning", "machine learning", "ML|applied ML|predictive modeling"),
    ("Natural Language Processing", "natural language processing", "NLP|text analytics|language models"),
]

# Always included as local skills (no ESCO concept)
LOCAL_SKILLS: List[Dict[str, str]] = [
    {
        "preferredLabel": "M-Pesa",
        "altLabels": "mpesa|mpesa integration|mobile money|safaricom mpesa",
        "category": "Fintech",
    },
    {
        "preferredLabel": "PesaLink",
        "altLabels": "pesa link|pesalink integration|bank transfer API",
        "category": "Fintech",
    },
]


def _norm_alts(raw: str) -> str:
    if not raw:
        return ""
    seen: Set[str] = set()
    parts: List[str] = []
    for piece in raw.replace("\n", "|").split("|"):
        p = piece.strip()
        key = p.lower()
        if p and key not in seen:
            seen.add(key)
            parts.append(p)
    return "|".join(parts)


def _category(broader: str) -> str:
    if not broader:
        return "Uncategorized"
    return broader.split("|")[0].strip()


def _load_esco_rows() -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    seen_uri: Set[str] = set()

    for fname in ESCO_FILES:
        path = ESCO_DIR / fname
        if not path.exists():
            raise FileNotFoundError(f"Missing ESCO file: {path}")

        with open(path, newline="", encoding="utf-8", errors="replace") as f:
            for raw in csv.DictReader(f):
                uri = (raw.get("conceptUri") or "").strip()
                preferred = (raw.get("preferredLabel") or "").strip()
                if not uri or not preferred:
                    continue
                if uri in seen_uri:
                    continue
                seen_uri.add(uri)

                rows.append({
                    "preferredLabel": preferred,
                    "altLabels": _norm_alts(raw.get("altLabels") or ""),
                    "category": _category(raw.get("broaderConceptPT") or ""),
                    "esco_uri": uri,
                    "source": "esco",
                    "skill_type": (raw.get("skillType") or "").strip(),
                    "reuse_level": (raw.get("reuseLevel") or "").strip(),
                })
    return rows


def _esco_index(rows: List[Dict[str, str]]) -> Dict[str, Dict[str, str]]:
    """Map lowercased ESCO preferredLabel -> row."""
    idx: Dict[str, Dict[str, str]] = {}
    for row in rows:
        idx[row["preferredLabel"].lower()] = row
    return idx


def _lookup_keys(row: Dict[str, str]) -> Set[str]:
    keys = {row["preferredLabel"].lower()}
    for alt in row.get("altLabels", "").split("|"):
        if alt.strip():
            keys.add(alt.strip().lower())
    return keys


def _bridge_rows(esco_rows: List[Dict[str, str]]) -> List[Dict[str, str]]:
    idx = _esco_index(esco_rows)
    bridges: List[Dict[str, str]] = []

    for short_label, esco_pref, extra_alts in BRIDGE_TARGETS:
        target = idx.get(esco_pref.lower())
        if not target:
            print(f"[WARN] Bridge target not found in ESCO: {esco_pref}")
            continue
        alts = _norm_alts(extra_alts)
        bridges.append({
            "preferredLabel": short_label,
            "altLabels": alts,
            "category": target["category"],
            "esco_uri": target["esco_uri"],
            "source": "ujuzi_bridge",
            "skill_type": target.get("skill_type", ""),
            "reuse_level": target.get("reuse_level", ""),
        })
    return bridges


def _legacy_supplements(
    esco_rows: List[Dict[str, str]],
    bridge_rows: List[Dict[str, str]],
) -> List[Dict[str, str]]:
    """Old prototype skills not covered by ESCO + bridges -> ujuzi_local."""
    covered: Set[str] = set()
    for row in esco_rows + bridge_rows + LOCAL_SKILLS:
        covered.update(_lookup_keys(row))

    supplements: List[Dict[str, str]] = []
    if not LEGACY.exists():
        return supplements

    with open(LEGACY, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for raw in reader:
            preferred = (raw.get("preferredLabel") or "").strip()
            if not preferred:
                continue
            if preferred.lower() in {"m-pesa", "pesalink"}:
                continue
            if preferred.lower() in covered:
                continue
            row = {
                "preferredLabel": preferred,
                "altLabels": _norm_alts(raw.get("altLabels") or ""),
                "category": (raw.get("category") or "Uncategorized").strip(),
                "esco_uri": "",
                "source": "ujuzi_local",
                "skill_type": "",
                "reuse_level": "",
            }
            supplements.append(row)
            covered.update(_lookup_keys(row))
    return supplements


def build() -> List[Dict[str, str]]:
    esco_rows = _load_esco_rows()
    bridge_rows = _bridge_rows(esco_rows)
    local_rows = [
        {**skill, "esco_uri": "", "source": "ujuzi_local", "skill_type": "", "reuse_level": ""}
        for skill in LOCAL_SKILLS
    ]
    supplements = _legacy_supplements(esco_rows, bridge_rows)

    # Order: ESCO first, local supplements, bridges last (short labels win in loader)
    return esco_rows + local_rows + supplements + bridge_rows


def _blank_close_match_fields(row: Dict[str, str]) -> Dict[str, str]:
    row.setdefault("close_match_esco_uri", "")
    row.setdefault("close_match_label", "")
    row.setdefault("close_match_score", "")
    return row


def _preserve_close_matches(
    rows: List[Dict[str, str]],
    existing_path: Path,
) -> List[Dict[str, str]]:
    """Keep manually approved close_match_* from the current dictionary file."""
    if not existing_path.exists():
        return rows

    preserved: Dict[str, Dict[str, str]] = {}
    with open(existing_path, newline="", encoding="utf-8") as f:
        for raw in csv.DictReader(f):
            if (raw.get("close_match_esco_uri") or "").strip():
                preserved[(raw.get("preferredLabel") or "").strip()] = {
                    "close_match_esco_uri": (raw.get("close_match_esco_uri") or "").strip(),
                    "close_match_label": (raw.get("close_match_label") or "").strip(),
                    "close_match_score": (raw.get("close_match_score") or "").strip(),
                }

    for row in rows:
        hit = preserved.get(row.get("preferredLabel", ""))
        if hit:
            row.update(hit)
    return rows


def write_csv(rows: List[Dict[str, str]]) -> None:
    normalized = [_blank_close_match_fields(dict(r)) for r in rows]
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(normalized)


def main() -> None:
    import os

    rows = build()
    rows = [_blank_close_match_fields(dict(r)) for r in rows]
    rows = _preserve_close_matches(rows, OUT)

    link_close = os.getenv("UJUZI_LINK_ESCO_CLOSE_MATCHES", "true").lower() not in (
        "0", "false", "no",
    )
    if link_close:
        try:
            from ujuzi_graph.services.esco_close_match import apply_close_matches_to_rows

            rows, stats = apply_close_matches_to_rows(rows, preserve_existing=True)
            print(
                f"[INFO] ESCO close matches: linked={stats['linked']}, "
                f"below_threshold={stats['below_threshold']}, preserved={stats['preserved']}"
            )
        except Exception as exc:
            print(f"[WARN] ESCO close-match linking skipped: {exc}")

    write_csv(rows)

    sources: Dict[str, int] = {}
    for r in rows:
        sources[r["source"]] = sources.get(r["source"], 0) + 1

    print(f"Wrote {len(rows)} skills -> {OUT}")
    for src, count in sorted(sources.items()):
        print(f"  {src}: {count}")


if __name__ == "__main__":
    main()
