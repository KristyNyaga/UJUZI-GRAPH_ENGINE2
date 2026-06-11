"""BERT NER explicit skill extraction."""
import importlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import services.bert_ner_extraction as ner
import services.skill_extraction as se

importlib.reload(ner)
importlib.reload(se)
ner._pipeline = None

from backend import redact_pii, TAXONOMY
from tests.test_layer2_extraction import SAMPLE_CV


def test_bert_ner_ready():
    status = ner.bert_ner_status()
    if not status.get("ready"):
        print("SKIP: BERT NER model not trained")
        return
    assert status["loaded"] is True


def test_bert_ner_finds_skills():
    if not ner.bert_ner_ready():
        print("SKIP: BERT NER not ready")
        return
    redacted, _, _ = redact_pii(SAMPLE_CV)
    skills = ner.extract_bert_ner_skills(redacted, TAXONOMY)
    assert len(skills) >= 3, f"Expected NER hits, got {len(skills)}"
    assert all(s["extraction"] == "BERT-NER-Grounded" for s in skills)


def test_hybrid_pipeline_runs_with_ner():
    if not ner.bert_ner_ready():
        print("SKIP: BERT NER not ready")
        return
    os.environ["UJUZI_USE_BERT_NER"] = "true"
    redacted, _, _ = redact_pii(SAMPLE_CV)
    result = se.run_hybrid_extraction(redacted, TAXONOMY)
    assert len(result["explicit_skills"]) >= 15
    assert "BERT-NER" in result["bert_method"] or "PhraseMatcher" in result["bert_method"]


if __name__ == "__main__":
    test_bert_ner_ready()
    test_bert_ner_finds_skills()
    test_hybrid_pipeline_runs_with_ner()
    print("BERT NER tests passed.")
