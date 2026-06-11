"""Time full pipeline on a sample CV. Run: py -3.9 scripts/time_sample_cv.py"""
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SAMPLE_CV = """PROFESSIONAL SUMMARY
Results-driven Senior Software Engineer with 5+ years delivering scalable 
fintech systems across East Africa. Led cross-functional teams at Safaricom 
PLC and Equity Bank Kenya.

WORK EXPERIENCE

Lead Software Engineer — Equity Bank Kenya (2022–Present)
- Led a team of 6 engineers to architect and deploy a real-time mobile banking 
  platform (React Native + Node.js) on AWS, serving 1M+ customers
- Built Python ETL pipelines processing 3M+ daily M-Pesa transactions
- Designed microservices architecture using Docker and Kubernetes, reducing 
  infrastructure costs by 35%
- Mentored 3 junior developers and established Agile/Scrum sprint culture
- Collaborated with product, design, and cybersecurity teams for CBK compliance

Software Engineer — Andela Kenya (2019–2022)
- Developed RESTful APIs with Django and PostgreSQL for 4 fintech clients
- Implemented CI/CD pipelines via GitHub Actions, reducing release cycle 
  from 2 weeks to 2 days
- Delivered Flutter cross-platform mobile app (50,000 Play Store installs)

INDUSTRIAL ATTACHMENT — JKUAT ICT Department (2018)
- Built internal staff management portal using PHP and MySQL

TECHNICAL SKILLS
Python, JavaScript, TypeScript, SQL, Go
React, React Native, Flutter, Django, FastAPI, Node.js
PostgreSQL, MongoDB, Redis, Firebase, Elasticsearch
Docker, Kubernetes, AWS, GCP, Terraform, CI/CD, Linux
Machine Learning, TensorFlow, Scikit-learn, NLP
REST API, GraphQL, Microservices, Git
"""


def main() -> None:
    import importlib
    import backend
    import services.skill_extraction as se
    import services.sbert_extraction as sb
    from backend import (
        EXTRACTION_TAXONOMY,
        TAXONOMY,
        normalize_skills,
        redact_pii,
    )

    os.environ.setdefault("UJUZI_EXTRACTION_MODE", "fast")
    os.environ.setdefault("UJUZI_USE_SBERT", "true")

    importlib.reload(sb)
    importlib.reload(se)
    se._matcher_cache = None
    sb._label_cache = None
    sb._model = None

    match_tax = EXTRACTION_TAXONOMY or TAXONOMY
    mode = os.getenv("UJUZI_EXTRACTION_MODE", "fast")

    print("=" * 60)
    print("UJUZI PIPELINE TIMING — SAMPLE CV")
    print("=" * 60)
    print(f"Extraction mode: {mode}")
    print(f"Full taxonomy keys: {len(TAXONOMY)}")
    print(f"Extraction taxonomy keys: {len(match_tax)}")
    print(f"CV length: {len(SAMPLE_CV)} characters")
    print()

    # --- Cold: first request (no cache) ---
    print("--- COLD RUN (simulates first click after server start) ---")
    t0 = time.perf_counter()
    redacted, pii_log, pii_engine = redact_pii(SAMPLE_CV)
    t_l1 = time.perf_counter() - t0

    t0 = time.perf_counter()
    se._get_phrase_matcher(match_tax)
    t_matcher = time.perf_counter() - t0

    t0 = time.perf_counter()
    layer2 = se.run_hybrid_extraction(
        redacted,
        TAXONOMY,
        match_taxonomy=match_tax,
        lookup_taxonomy=TAXONOMY,
    )
    t_l2 = time.perf_counter() - t0

    t0 = time.perf_counter()
    all_skills = layer2["explicit_skills"] + layer2["implicit_skills"]
    normalized = normalize_skills(all_skills)
    t_l3 = time.perf_counter() - t0

    cold_total = t_l1 + t_matcher + t_l2 + t_l3
    print(f"Layer 1 PII redaction:        {t_l1:6.2f}s  ({len(pii_log)} items, engine={pii_engine})")
    print(f"PhraseMatcher build:          {t_matcher:6.2f}s")
    print(f"Layer 2 extraction:           {t_l2:6.2f}s")
    print(f"  explicit skills:            {len(layer2['explicit_skills'])}")
    print(f"  implicit skills:            {len(layer2['implicit_skills'])}")
    print(f"Layer 3 normalisation:        {t_l3:6.2f}s")
    print(f"COLD TOTAL:                   {cold_total:6.2f}s")
    print()

    # --- Warm: second request ---
    print("--- WARM RUN (simulates second CV / after warm-up) ---")
    t0 = time.perf_counter()
    redacted2, pii_log2, _ = redact_pii(SAMPLE_CV)
    t_l1w = time.perf_counter() - t0

    t0 = time.perf_counter()
    layer2w = se.run_hybrid_extraction(
        redacted2,
        TAXONOMY,
        match_taxonomy=match_tax,
        lookup_taxonomy=TAXONOMY,
    )
    t_l2w = time.perf_counter() - t0

    t0 = time.perf_counter()
    normalize_skills(layer2w["explicit_skills"] + layer2w["implicit_skills"])
    t_l3w = time.perf_counter() - t0

    warm_total = t_l1w + t_l2w + t_l3w
    print(f"Layer 1 PII redaction:        {t_l1w:6.2f}s")
    print(f"Layer 2 extraction:           {t_l2w:6.2f}s")
    print(f"Layer 3 normalisation:        {t_l3w:6.2f}s")
    print(f"WARM TOTAL:                   {warm_total:6.2f}s")
    print()

    print("--- SKILLS FOUND (explicit sample) ---")
    for s in layer2w["explicit_skills"][:20]:
        print(f"  [{s['extraction'][:12]:12}] {s['skill_name']}")
    if len(layer2w["explicit_skills"]) > 20:
        print(f"  ... +{len(layer2w['explicit_skills']) - 20} more")
    print()
    print("--- SKILLS FOUND (implicit) ---")
    for s in layer2w["implicit_skills"]:
        print(f"  {s['skill_name']}")
    print()
    print("Note: With server warm-up enabled, cold PhraseMatcher + model load")
    print("happens at startup — user-facing time ≈ WARM TOTAL.")


if __name__ == "__main__":
    main()
