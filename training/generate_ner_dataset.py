"""
Generate synthetic BIO-tagged NER data for skill fine-tuning.

Reads preferred labels from Master_Skills_Dictionary (extraction taxonomy)
and writes JSON files used by train_skill_ner.py.

Usage (from project root):
    py -3.9 training/generate_ner_dataset.py
    py -3.9 training/generate_ner_dataset.py --max-skills 150 --sentences-per-skill 5
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ujuzi_graph.taxonomy.loader import EXTRACTION_TAXONOMY, TAXONOMY, load_taxonomy

DATA_DIR = Path(__file__).resolve().parent / "data"

# CV-style sentence templates — {skill} is replaced with a taxonomy phrase
TEMPLATES = [
    "Experienced with {skill} in production fintech systems.",
    "Built and maintained solutions using {skill} for enterprise clients.",
    "Led delivery of features with {skill} and cross-functional teams.",
    "Strong hands-on background in {skill} across agile sprints.",
    "Designed scalable architecture leveraging {skill} on cloud infrastructure.",
    "Mentored engineers on best practices for {skill}.",
    "Implemented integrations with {skill} in high-traffic environments.",
    "Proficient in {skill} for backend and API development.",
    "Used {skill} to improve reliability and deployment velocity.",
    "Technical skills include {skill} and related tooling.",
]

NEGATIVE_TEMPLATES = [
    "Managed stakeholder communication and quarterly planning sessions.",
    "Coordinated vendor contracts and procurement documentation.",
    "Prepared board reports and executive summary decks.",
    "Organised team offsite events and onboarding schedules.",
]


def _skill_phrases(max_skills: int) -> list[str]:
    load_taxonomy()
    source = EXTRACTION_TAXONOMY or TAXONOMY
    preferred = sorted({meta["preferred"] for meta in source.values()})
    # Prefer shorter labels for cleaner token alignment
    preferred.sort(key=lambda s: (len(s.split()), len(s)))
    if max_skills > 0:
        preferred = preferred[:max_skills]
    return preferred


def _tokenize_simple(text: str) -> list[str]:
    return re.findall(r"\w+(?:[-+./]\w+)*|[^\w\s]", text)


def _bio_tags(tokens: list[str], skill_tokens: list[str]) -> list[str]:
    """Assign O / B-SKILL / I-SKILL for one occurrence of skill_tokens in tokens."""
    tags = ["O"] * len(tokens)
    if not skill_tokens:
        return tags
    n = len(skill_tokens)
    for i in range(len(tokens) - n + 1):
        window = [t.lower() for t in tokens[i : i + n]]
        if window == [t.lower() for t in skill_tokens]:
            tags[i] = "B-SKILL"
            for j in range(1, n):
                tags[i + j] = "I-SKILL"
            break
    return tags


def _example_from_sentence(sentence: str, skill_phrase: str) -> dict | None:
    tokens = _tokenize_simple(sentence)
    skill_tokens = _tokenize_simple(skill_phrase)
    tags = _bio_tags(tokens, skill_tokens)
    if "B-SKILL" not in tags:
        return None
    return {"tokens": tokens, "ner_tags": tags, "skill": skill_phrase}


def build_dataset(
    max_skills: int,
    sentences_per_skill: int,
    negative_count: int,
    seed: int,
) -> tuple[list[dict], list[dict]]:
    random.seed(seed)
    skills = _skill_phrases(max_skills)
    if not skills:
        raise SystemExit("No skills in taxonomy. Check data/Master_Skills_Dictionary.csv")

    examples: list[dict] = []
    for skill in skills:
        picks = random.sample(TEMPLATES, k=min(sentences_per_skill, len(TEMPLATES)))
        for tmpl in picks:
            sentence = tmpl.format(skill=skill)
            ex = _example_from_sentence(sentence, skill)
            if ex:
                examples.append(ex)

    for tmpl in random.sample(NEGATIVE_TEMPLATES, k=min(negative_count, len(NEGATIVE_TEMPLATES))):
        tokens = _tokenize_simple(tmpl)
        examples.append({"tokens": tokens, "ner_tags": ["O"] * len(tokens), "skill": None})

    random.shuffle(examples)
    split = max(1, int(len(examples) * 0.85))
    train = examples[:split]
    eval_set = examples[split:] or examples[-max(1, len(examples) // 10) :]
    return train, eval_set


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate NER training JSON from taxonomy")
    parser.add_argument("--max-skills", type=int, default=300, help="Cap skills used (0 = all)")
    parser.add_argument("--sentences-per-skill", type=int, default=3)
    parser.add_argument("--negative-count", type=int, default=40, help="Non-skill sentences")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out-dir", type=Path, default=DATA_DIR)
    args = parser.parse_args()

    train, eval_set = build_dataset(
        args.max_skills,
        args.sentences_per_skill,
        args.negative_count,
        args.seed,
    )
    args.out_dir.mkdir(parents=True, exist_ok=True)

    train_path = args.out_dir / "ner_train.json"
    eval_path = args.out_dir / "ner_eval.json"
    train_path.write_text(json.dumps(train, indent=2), encoding="utf-8")
    eval_path.write_text(json.dumps(eval_set, indent=2), encoding="utf-8")

    skill_hits = sum(1 for ex in train if "B-SKILL" in ex["ner_tags"])
    print(f"Wrote {len(train)} train + {len(eval_set)} eval examples")
    print(f"  Train sentences with SKILL span: {skill_hits}")
    print(f"  {train_path}")
    print(f"  {eval_path}")
    print("\nNext: py -3.9 training/train_skill_ner.py")


if __name__ == "__main__":
    main()
