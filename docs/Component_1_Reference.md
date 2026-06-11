# Ujuzi Graph — Component 1 Reference Guide

**Privacy-first CV skill extraction and ESCO mapping**

Version: 1.0 | Project: ujuzi-graph

---

## 1. Big Picture

Component 1 is a **4-layer pipeline** that turns raw CV text into a **skill profile with ESCO URIs**. Those URIs can be sent to Component 2 for job matching and learning paths.

```
Browser (index.html)
    |  POST /process-cv
    v
backend.py  -->  Layer 1: PII Redaction
            -->  Layer 2: Skill Extraction
            -->  Layer 3: Normalization
            -->  Layer 4: Skill Profile JSON
    |  POST /career-match (optional)
    v
ujuzi_graph/career/bridge.py  -->  Component 2 graph engine
```

**Run Component 1:**
```
py -3.9 -m uvicorn backend:app --reload --port 8000
```
Open: **http://127.0.0.1:8000/** (not file:// — required for API calls).

---

## 2. Project Layout (Component 1)

| Path | Role |
|------|------|
| backend.py | Main FastAPI app — orchestrates all 4 layers |
| index.html | Dashboard UI (served at /) |
| frontend/index.html | Copy of the UI |
| ujuzi_graph/ | Real Python package (the engine) |
| services/ | Backward-compat re-exports — prefer ujuzi_graph.services |
| data/Master_Skills_Dictionary.csv | Skill dictionary (1,441 skills + ESCO URIs) |
| data/esco_data/ | Raw ESCO CSVs (dictionary build time) |
| models/all-MiniLM-L6-v2/ | SBERT model for semantic matching |
| models/skill-ner/ | Fine-tuned BERT NER for skill spans |
| scripts/ | Build dictionary, benchmarks, utilities |
| training/ | NER training data + scripts |
| tests/ | Unit tests |
| requirements.txt | Python dependencies |

**Not Component 1 runtime:** component_2/ (friend's Django app — only via career/bridge.py).

---

## 3. Startup (Before Any CV)

When uvicorn starts:

1. **ujuzi_graph/taxonomy/loader.py** — `load_taxonomy()`
   - Reads data/Master_Skills_Dictionary.csv into memory
   - TAXONOMY — full lookup (~8,393 keys: preferred + alt labels)
   - EXTRACTION_TAXONOMY — smaller subset for fast Layer 2 (~1,149 entries)
   - Each entry: preferred, category, esco_uri, close_match_esco_uri, matching_uri

2. **backend.py** — `_warmup_layer2_on_startup()`
   - Calls warmup_layer2() — pre-loads PhraseMatcher, SBERT, BERT NER

---

## 4. Layer 1 — PII Redaction

**Goal:** Remove names, emails, phones, etc. before any ML runs.

| File | Method | What it does |
|------|--------|--------------|
| backend.py | redact_pii() | Entry point — Presidio or regex fallback |
| backend.py | redact_pii_regex() | Regex + Kenyan name/org lists |
| ujuzi_graph/services/pii_redaction.py | redact_pii_presidio() | Microsoft Presidio + spaCy |
| | presidio_available() | Check if Presidio is ready |
| | _build_custom_recognizers() | Kenyan phone, KRA PIN, locations |

**Input:** raw CV string  
**Output:** (redacted_text, pii_log, engine_label)

**Tags:** [REDACTED_NAME], [REDACTED_EMAIL], [REDACTED_ORG], etc.

**Env:** UJUZI_USE_PRESIDIO=true|false

---

## 5. Layer 2 — Hybrid Skill Extraction

**Goal:** Find skill names in redacted CV text (explicit + implicit).

| File | Method | What it does |
|------|--------|--------------|
| skill_extraction.py | run_hybrid_extraction() | Main Layer 2 entry |
| | extract_explicit_skills() | All explicit extractors, merged |
| | _extract_explicit_phrase_matcher() | spaCy PhraseMatcher vs taxonomy |
| | _extract_explicit_ngram_fallback() | Word n-grams fallback |
| bert_ner_extraction.py | extract_bert_ner_skills() | BERT NER spans → taxonomy |
| sbert_extraction.py | extract_sbert_skills() | SBERT on unmatched CV lines |
| skill_extraction.py | extract_implicit_skills() | Rules + SBERT implicit |
| | _extract_implicit_rules() | Regex contextual rules |
| sbert_extraction.py | extract_sbert_implicit_skills() | Semantic implicit inference |

**Output fields:**
- explicit_skills[] — type: Explicit
- implicit_skills[] — type: Implicit
- bert_method, implicit_method — which engines contributed

Each skill: skill_id, skill_name, type, category, confidence, extraction

**Env vars:**
- UJUZI_EXTRACTION_MODE=fast|full
- UJUZI_USE_SBERT=true
- UJUZI_SBERT_THRESHOLD=0.38
- UJUZI_USE_BERT_NER=true

---

## 6. Layer 3 — Normalization

**Goal:** Map extracted names to canonical labels + ESCO metadata.

| File | Method |
|------|--------|
| backend.py | normalize_skills() |

For each skill:
- Found in TAXONOMY → esco_uri, close_match_esco_uri, matching_uri, match_type
- Not found → matching_uri: null, match_type: "none"
- Deduplicates by canonical name

**matching_uri logic (from dictionary at load time):**
```
matching_uri = esco_uri OR close_match_esco_uri
match_type   = "esco" OR "close_match" OR "none"
```

**esco_close_match.py** — used when building the dictionary (offline), not per CV request.

---

## 7. Layer 4 — Skill Profile JSON

Built in backend.py → process_cv():

| Field | Contents |
|-------|----------|
| layer_4_profile.skills | Every normalized skill with full metadata |
| layer_4_profile.skills_for_matching | Only skills WITH matching_uri → Component 2 |
| layer_4_profile.summary | Counts: total, explicit, implicit, esco, close_match, unmatched |

**Component 2 handoff:**
```
skills_for_matching[].matching_uri
    → bridge.match_careers()
    → process_and_save_resume()
    → rank_jobs_and_find_gaps()
```

---

## 8. API Endpoints (backend.py)

| Endpoint | Method | Function | Purpose |
|----------|--------|----------|---------|
| / | GET | ui() | Serves index.html |
| /process-cv | POST | process_cv() | Full L1-L4 pipeline |
| /career-match | POST | career_match() | URIs to Component 2 |
| /health | GET | health() | Status, models, taxonomy |
| /taxonomy/stats | GET | taxonomy_stats() | Category breakdown |

**process_cv() flow:**
```
redact_pii()
  → run_hybrid_extraction()
  → normalize_skills()
  → build layer_4_profile
  → return CVResponse
```

---

## 9. UI (index.html)

| Function | Purpose |
|----------|---------|
| runPipeline() | POST /process-cv, render Steps 1-4 |
| renderStep1() | PII summary + redacted text |
| renderStep2() | Explicit / implicit skill tabs |
| renderNormalization() | Step 3 — esco / close_match / none badges |
| renderStep4() | JSON + stats; stores window._lastPipeline |
| matchCareers() | POST /career-match |
| renderCareerMatch() | Step 5 — job rankings |
| renderMockData() | Offline fallback (NO URIs — avoid this) |

---

## 10. Package Map (ujuzi_graph/)

```
ujuzi_graph/
├── config.py                 # Central paths
├── taxonomy/
│   └── loader.py             # load_taxonomy(), TAXONOMY globals
├── services/
│   ├── pii_redaction.py      # Layer 1 Presidio
│   ├── skill_extraction.py   # Layer 2 orchestrator
│   ├── sbert_extraction.py   # SBERT explicit + implicit
│   ├── bert_ner_extraction.py # BERT NER
│   └── esco_close_match.py   # Offline ESCO linking
├── career/
│   └── bridge.py             # Component 2 handoff
└── api/
    └── app.py                # Re-exports backend.app
```

---

## 11. Data Files

### Master_Skills_Dictionary.csv

| Column | Used for |
|--------|----------|
| preferredLabel | Canonical skill name |
| altLabels | Aliases (Python\|py) |
| category | UI grouping |
| esco_uri | Direct ESCO link |
| close_match_esco_uri | SBERT-linked ESCO for local terms |
| source | esco, ujuzi_local, etc. |

Built by: scripts/build_master_skills_dictionary.py, scripts/suggest_esco_close_matches.py

---

## 12. One CV — Data at Each Step

```
RAW CV TEXT
    ↓ Layer 1
redacted_text + pii_log
    ↓ Layer 2
explicit_skills[] + implicit_skills[]   (names only, no URIs)
    ↓ Layer 3
normalized_skills[]   (+ esco_uri, matching_uri, match_type)
    ↓ Layer 4
layer_4_profile {
  skills: [...],
  skills_for_matching: [...],   ← sent to Component 2
  summary: { esco_matched_count, close_match_count, ... }
}
```

---

## 13. Environment Variables

| Variable | Default | Effect |
|----------|---------|--------|
| UJUZI_WARMUP | true | Pre-load models on startup |
| UJUZI_EXTRACTION_MODE | fast | Smaller extraction taxonomy |
| UJUZI_USE_PRESIDIO | true | Presidio vs regex PII |
| UJUZI_USE_SBERT | true | SBERT extraction |
| UJUZI_USE_BERT_NER | true | BERT NER extraction |

---

## 14. Three Files to Remember

1. **backend.py** — wires the pipeline and exposes APIs
2. **ujuzi_graph/services/skill_extraction.py** — finds skills in text
3. **data/Master_Skills_Dictionary.csv** — turns names into ESCO URIs

---

## 15. Scripts & Training (Not Runtime)

| Path | Purpose |
|------|---------|
| scripts/build_master_skills_dictionary.py | Merge ESCO + local skills |
| scripts/suggest_esco_close_matches.py | Fill close_match columns |
| scripts/benchmark_layer2.py | Speed tests |
| training/train_skill_ner.py | Train BERT NER |
| training/generate_ner_dataset.py | NER training JSON |

---

*Generated for ujuzi-graph Component 1. Open http://127.0.0.1:8000/ with uvicorn running.*
