"""
Suggest / apply SBERT close matches for ujuzi_local skills without esco_uri.

Run:
  py -3.9 scripts/suggest_esco_close_matches.py
  py -3.9 scripts/suggest_esco_close_matches.py --dry-run
  py -3.9 scripts/suggest_esco_close_matches.py --force
  py -3.9 scripts/suggest_esco_close_matches.py --query "M-Pesa mobile money Kenya"
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ujuzi_graph.config import MASTER_SKILLS_DICTIONARY  # noqa: E402
from ujuzi_graph.services.esco_close_match import (  # noqa: E402
    CLOSE_MATCH_THRESHOLD,
    apply_close_matches_to_rows,
    build_local_embed_text,
    find_close_matches,
    load_esco_candidates,
)

DICT_PATH = MASTER_SKILLS_DICTIONARY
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


def _load_dictionary(path: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for raw in reader:
            row = {k: (raw.get(k) or "").strip() for k in FIELDNAMES}
            rows.append(row)
    return rows


def _write_dictionary(path: Path, rows: list[dict[str, str]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def _print_query_matches(query: str, threshold: float, top_k: int) -> None:
    local_row = {
        "preferredLabel": query,
        "altLabels": "",
        "category": "",
    }
    matches = find_close_matches([local_row], threshold=0.0, top_k=top_k)
    entry = matches[query]
    print(f"Query: {query}")
    print(f"Threshold: {threshold}")
    for i, cand in enumerate(entry["top_candidates"], 1):
        flag = " <-- above threshold" if cand["score"] >= threshold else ""
        print(
            f"  {i}. {cand['score']:.4f}  {cand['label']}\n"
            f"     {cand['esco_uri']}{flag}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="SBERT ESCO close-match linker")
    parser.add_argument(
        "--dictionary",
        type=Path,
        default=DICT_PATH,
        help="Path to Master_Skills_Dictionary.csv",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=CLOSE_MATCH_THRESHOLD,
        help=f"Min cosine score (default {CLOSE_MATCH_THRESHOLD})",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print suggestions without writing CSV",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing close_match_* values",
    )
    parser.add_argument(
        "--query",
        type=str,
        default="",
        help="Ad-hoc query string instead of updating the dictionary",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Candidates to show for --query",
    )
    args = parser.parse_args()

    if args.query:
        _print_query_matches(args.query, args.threshold, args.top_k)
        return

    if not args.dictionary.exists():
        print(f"Dictionary not found: {args.dictionary}")
        sys.exit(1)

    rows = _load_dictionary(args.dictionary)
    local_targets = [
        r for r in rows
        if r.get("source") == "ujuzi_local" and not r.get("esco_uri")
    ]
    print(f"ujuzi_local without esco_uri: {len(local_targets)}")

    if args.dry_run:
        matches = find_close_matches(local_targets, threshold=args.threshold)
        for row in local_targets:
            pref = row["preferredLabel"]
            m = matches.get(pref, {})
            print(f"\n{pref} ({row.get('category', '')})")
            for cand in m.get("top_candidates", [])[:3]:
                mark = " *" if cand["score"] >= args.threshold else ""
                print(f"  {cand['score']:.4f}  {cand['label']}{mark}")
            if m.get("close_match_esco_uri"):
                print(f"  -> {m['close_match_label']}")
        return

    updated, stats = apply_close_matches_to_rows(
        rows,
        threshold=args.threshold,
        preserve_existing=not args.force,
    )
    _write_dictionary(args.dictionary, updated)

    print(f"Wrote {args.dictionary}")
    print(
        f"  linked: {stats['linked']}, below_threshold: {stats['below_threshold']}, "
        f"preserved: {stats['preserved']}"
    )

    samples = ["M-Pesa", "PesaLink", "Docker", "React", "Apache Spark"]
    by_pref = {r["preferredLabel"]: r for r in updated}
    print("\nSample mappings:")
    for name in samples:
        r = by_pref.get(name)
        if not r:
            continue
        print(
            f"  {name}: {r.get('close_match_label') or '(none)'} "
            f"[{r.get('close_match_score') or '-'}]"
        )


if __name__ == "__main__":
    main()
