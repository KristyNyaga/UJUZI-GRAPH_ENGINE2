"""Layer 2 — PhraseMatcher + SBERT + implicit rule extraction."""
import importlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import backend
from backend import EXTRACTION_TAXONOMY, TAXONOMY, redact_pii
import services.skill_extraction as se
import services.sbert_extraction as sbert_mod

importlib.reload(sbert_mod)
importlib.reload(se)
se._matcher_cache = None
sbert_mod._label_cache = None
sbert_mod._model = None

MATCH_TAXONOMY = EXTRACTION_TAXONOMY or TAXONOMY


def _explicit(redacted):
    return se.extract_explicit_skills(
        redacted, TAXONOMY, match_taxonomy=MATCH_TAXONOMY, lookup_taxonomy=TAXONOMY
    )


def _hybrid(redacted):
    return se.run_hybrid_extraction(
        redacted, TAXONOMY, match_taxonomy=MATCH_TAXONOMY, lookup_taxonomy=TAXONOMY
    )

SAMPLE_CV = """Jane Wanjiku Mwangi
Nairobi, Kenya | jane.mwangi@email.com | +254 722 456 789

PROFESSIONAL SUMMARY
Results-driven Senior Software Engineer with 5+ years delivering scalable
fintech systems across East Africa. Led cross-functional teams at Safaricom
PLC and Equity Bank Kenya.

WORK EXPERIENCE

Lead Software Engineer — Equity Bank Kenya (2022–Present)
- Led a team of 6 engineers to architect and deploy a real-time mobile banking
  platform (React Native + Node.js) on AWS, serving 1M+ customers
- Built Python ETL pipelines processing 3M+ daily M-Pesa transactions
- Designed microservices architecture using Docker and Kubernetes
- Mentored 3 junior developers and established Agile/Scrum sprint culture
- Collaborated with product, design, and cybersecurity teams for CBK compliance

Software Engineer — Andela Kenya (2019–2022)
- Developed RESTful APIs with Django and PostgreSQL for 4 fintech clients
- Implemented CI/CD pipelines via GitHub Actions, reducing release cycle
  from 2 weeks to 2 days

TECHNICAL SKILLS
Python, JavaScript, TypeScript, SQL, Go
React, React Native, Flutter, Django, FastAPI, Node.js
PostgreSQL, MongoDB, Redis, Firebase, Elasticsearch
Docker, Kubernetes, AWS, GCP, Terraform, CI/CD, Linux
Machine Learning, TensorFlow, Scikit-learn, NLP
REST API, GraphQL, Microservices, Git
"""


def _redacted_cv():
    redacted, _, _ = redact_pii(SAMPLE_CV)
    return redacted


def test_explicit_phrase_matcher_finds_core_skills():
    os.environ["UJUZI_USE_SBERT"] = "false"
    redacted = _redacted_cv()
    explicit = _explicit(redacted)
    names = {s["skill_name"] for s in explicit}

    for skill in (
        "Python", "Django", "Docker", "Kubernetes", "PostgreSQL",
        "React Native", "Node.js", "AWS", "Git", "Microservices",
    ):
        assert skill in names, f"Missing explicit skill: {skill}"

    assert all(s["extraction"] == "PhraseMatcher-Vocabulary-Match" for s in explicit)
    assert all(s["type"] == "Explicit" for s in explicit)


def test_explicit_skills_section_boost():
    os.environ["UJUZI_USE_SBERT"] = "false"
    redacted = _redacted_cv()
    explicit = _explicit(redacted)
    skills_in_section = {s["skill_name"] for s in explicit if s["confidence"] >= 0.92}
    assert "Python" in skills_in_section or "Django" in skills_in_section


def test_implicit_skills_from_redacted_text():
    redacted = _redacted_cv()
    implicit = se.extract_implicit_skills(redacted, TAXONOMY)
    names = {s["skill_name"] for s in implicit}

    for skill in ("Leadership", "Team Management", "Mentorship", "Agile", "M-Pesa"):
        assert skill in names, f"Missing implicit skill: {skill}"

    assert all(s["type"] == "Implicit" for s in implicit)
    allowed = {"Contextual-Rule-Inference", "SBERT-Implicit-Inference"}
    assert all(s["extraction"] in allowed for s in implicit)


def test_no_pii_in_skill_matches():
    redacted = _redacted_cv()
    layer2 = _hybrid(redacted)
    all_skills = layer2["explicit_skills"] + layer2["implicit_skills"]

    for s in all_skills:
        token = (s.get("matched_token") or "").lower()
        assert "jane" not in token
        assert "equity bank" not in token
        assert "safaricom" not in token
        assert "wanjiku" not in token


def test_hybrid_extraction_counts():
    redacted = _redacted_cv()
    result = _hybrid(redacted)
    assert result["total_raw"] == len(result["explicit_skills"]) + len(result["implicit_skills"])
    assert len(result["explicit_skills"]) >= 15
    assert len(result["implicit_skills"]) >= 3


def test_sbert_adds_semantic_skills_when_enabled():
    if not sbert_mod.sbert_available():
        print("SKIP: sentence-transformers not installed")
        return
    if not sbert_mod._local_model_path():
        print("SKIP: local SBERT model not at models/all-MiniLM-L6-v2")
        return

    os.environ["UJUZI_USE_SBERT"] = "true"
    sbert_mod._label_cache = None
    sbert_mod._model = None

    try:
        sbert_mod._load_model()
    except Exception as exc:
        print(f"SKIP: SBERT model not loadable ({exc})")
        return

    redacted = _redacted_cv()
    with_sbert = _explicit(redacted)
    os.environ["UJUZI_USE_SBERT"] = "false"
    without_sbert = _explicit(redacted)

    sbert_hits = [s for s in with_sbert if s["extraction"] == "SBERT-Semantic-Match"]
    assert len(with_sbert) >= len(without_sbert)
    assert len(sbert_hits) >= 1, "Expected at least one SBERT semantic match"


def test_implicit_deduped_against_explicit():
    redacted = _redacted_cv()
    result = _hybrid(redacted)
    explicit_names = {s["skill_name"] for s in result["explicit_skills"]}
    implicit_names = {s["skill_name"] for s in result["implicit_skills"]}
    assert not explicit_names.intersection(implicit_names)


if __name__ == "__main__":
    test_explicit_phrase_matcher_finds_core_skills()
    test_explicit_skills_section_boost()
    test_implicit_skills_from_redacted_text()
    test_no_pii_in_skill_matches()
    test_hybrid_extraction_counts()
    test_sbert_adds_semantic_skills_when_enabled()
    test_implicit_deduped_against_explicit()
    print("All Layer 2 tests passed.")
