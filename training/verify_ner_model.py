"""
Smoke-test the fine-tuned skill-ner model after training.

Usage:
    py -3.9 training/verify_ner_model.py
"""
from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

SAMPLE_LINES = [
    "Built Python ETL pipelines processing daily M-Pesa transactions.",
    "Deployed microservices on AWS using Docker and Kubernetes.",
    "Managed stakeholder communication and quarterly planning sessions.",
]


def main() -> None:
    from ujuzi_graph.services.bert_ner_extraction import bert_ner_status, extract_bert_ner_skills
    from ujuzi_graph.taxonomy.loader import TAXONOMY, load_taxonomy

    load_taxonomy()
    status = bert_ner_status()
    print("BERT NER status:", status)

    if not status.get("ready"):
        raise SystemExit(
            "\nModel not ready. Train first:\n"
            "  py -3.9 training/generate_ner_dataset.py\n"
            "  py -3.9 training/train_skill_ner.py"
        )

    print("\nSample inference:")
    for line in SAMPLE_LINES:
        skills = extract_bert_ner_skills(line, TAXONOMY, min_score=0.5)
        names = [s["skill_name"] for s in skills]
        print(f"  Line: {line[:60]}...")
        print(f"  Skills: {names or '(none)'}\n")

    print("OK — skill-ner is loaded and responding.")


if __name__ == "__main__":
    main()
