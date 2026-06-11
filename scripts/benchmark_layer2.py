"""Quick Layer 2 timing benchmark. Run: py -3.9 scripts/benchmark_layer2.py"""
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import importlib
import backend
import services.skill_extraction as se
import services.sbert_extraction as sb
from backend import EXTRACTION_TAXONOMY, TAXONOMY, redact_pii

importlib.reload(sb)
importlib.reload(se)
se._matcher_cache = None
sb._label_cache = None
sb._model = None

SAMPLE_CV = """Jane Wanjiku Mwangi
Nairobi, Kenya | jane.mwangi@email.com | +254 722 456 789
Lead Software Engineer — Equity Bank Kenya
TECHNICAL SKILLS
Python, JavaScript, Django, Docker, Kubernetes, PostgreSQL, React Native, AWS, Git
- Led a team of 6 engineers on M-Pesa payment integration
- Mentored junior developers using Agile sprints
"""

os.environ["UJUZI_USE_SBERT"] = "true"
redacted, _, _ = redact_pii(SAMPLE_CV)

match_tax = EXTRACTION_TAXONOMY or TAXONOMY
mode = os.getenv("UJUZI_EXTRACTION_MODE", "fast")
print(f"Mode: {mode}")
print(f"Full taxonomy keys: {len(TAXONOMY)}")
print(f"Extraction taxonomy keys: {len(match_tax)}")

t0 = time.time()
se._get_phrase_matcher(match_tax)
print(f"PhraseMatcher build (first time): {time.time() - t0:.2f}s")

t0 = time.time()
layer2 = se.run_hybrid_extraction(
    redacted, TAXONOMY, match_taxonomy=match_tax, lookup_taxonomy=TAXONOMY
)
first = time.time() - t0
print(f"Layer 2 first run (cold): {first:.2f}s")
print(f"  explicit: {len(layer2['explicit_skills'])}, implicit: {len(layer2['implicit_skills'])}")

t0 = time.time()
se.run_hybrid_extraction(
    redacted, TAXONOMY, match_taxonomy=match_tax, lookup_taxonomy=TAXONOMY
)
second = time.time() - t0
print(f"Layer 2 second run (warm): {second:.2f}s")
