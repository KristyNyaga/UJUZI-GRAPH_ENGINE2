# Sample CV Walkthrough — Line by Line

**CV:** Jane Wanjiku (built-in sample from index.html)  
**Pipeline run:** Live output from POST /process-cv  
**Result:** 50 skills total → 50 URIs in skills_for_matching (23 direct ESCO, 27 close-match)

---

## Overview

```
CV text (raw)
    → Layer 1: redact PII (names, email, phone, orgs)
    → Layer 2: find 43 explicit + 7 implicit skills
    → Layer 3: attach ESCO / close-match URIs from dictionary
    → Layer 4: skills_for_matching (50 URIs ready for Component 2)
```

---

## Layer 1 — What happens to the text first

**Original (top of CV):**
```
Jane Wanjiku Mwangi
Nairobi, Kenya | jane.mwangi@email.com | +254 722 456 789
...
Led cross-functional teams at Safaricom PLC and Equity Bank Kenya.
```

**After redaction (simplified):**
```
[REDACTED_NAME] Mwangi
[REDACTED_LOCATION], Kenya | [REDACTED_EMAIL] | [REDACTED_PHONE]
...
Led cross-functional teams at [REDACTED_ORG] and [REDACTED_ORG].
```

Layer 2 only ever sees the **redacted** text. Skill names like Python, Django, AWS stay visible; personal data is stripped.

---

## Layer 2 — CV section by section

Layer 2 uses three engines for **explicit** skills:
- **PhraseMatcher** — exact phrase hit in dictionary (40 skills on this CV)
- **SBERT** — semantic match on lines PhraseMatcher missed (3 skills)
- **BERT-NER** — active but no extra hits on this run

**Implicit** skills use **Rules** only on this CV (7 skills) — triggered by context like "Led team", "ETL", "fintech".

---

### Section A — Professional summary

| CV text | Layer 2 finds | Method | Type |
|---------|---------------|--------|------|
| "Senior Software Engineer" | (no skill — job title, not in taxonomy as skill) | — | — |
| "Led cross-functional teams" | **Collaboration** | PhraseMatcher on alt label "cross-functional" | Explicit |
| "Led cross-functional teams" | **Leadership** | Rule: "Led ... team" | Implicit |
| "Led cross-functional teams" | **Team Management** | Rule: "Led ... team" | Implicit |
| "fintech systems" | **Backend Development** | Rule: "fintech" | Implicit |
| "fintech systems" | **PesaLink** | Rule: "fintech" | Implicit |
| Summary line (no direct tech keyword) | **DevOps** | SBERT semantic (low confidence 0.42) | Explicit |
| Summary line | **Mentorship** | SBERT semantic | Explicit |

---

### Section B — Equity Bank role (bullets)

| CV text | Layer 2 finds | Method |
|---------|---------------|--------|
| "React Native + Node.js" | **React Native**, **Node.js** | PhraseMatcher |
| "on AWS" | **AWS** | PhraseMatcher |
| "Python ETL pipelines" | **Python** | PhraseMatcher |
| "Python ETL pipelines" | **data engineering** | Rule on "ETL" |
| "M-Pesa transactions" | **M-Pesa** | PhraseMatcher |
| "Docker and Kubernetes" | **Docker**, **Kubernetes** | PhraseMatcher |
| "microservices architecture" | **Microservices** | PhraseMatcher |
| "Agile/Scrum sprint culture" | **Agile**, **Scrum** | PhraseMatcher |
| "cybersecurity ... CBK compliance" | **cyber security** | Rule on "CBK compliance" |
| "real-time mobile banking platform" | **system design** | Rule on platform/architecture phrase |

---

### Section C — Andela role

| CV text | Layer 2 finds | Method |
|---------|---------------|--------|
| "RESTful APIs with Django and PostgreSQL" | **REST API**, **Django**, **PostgreSQL** | PhraseMatcher |
| "CI/CD pipelines via GitHub Actions" | **CI/CD** | PhraseMatcher |
| "Flutter cross-platform mobile app" | **Flutter** | PhraseMatcher |

---

### Section D — JKUAT attachment

| CV text | Layer 2 finds | Method |
|---------|---------------|--------|
| "PHP and MySQL" | **PHP**, **MySQL** | PhraseMatcher |

---

### Section E — TECHNICAL SKILLS block

This is where PhraseMatcher does most of the work (high confidence ~0.94):

**Found explicitly:** Python, JavaScript, TypeScript, SQL, Go, React, React Native, Flutter, Django, FastAPI, Node.js, PostgreSQL, MongoDB, Redis, Firebase, Elasticsearch, Docker, Kubernetes, AWS, GCP, Terraform, CI/CD, Linux, Machine Learning, TensorFlow, Scikit-learn, NLP, REST API, GraphQL, Microservices, Git

Many were already found in experience bullets — Layer 2 **deduplicates** by skill name before Layer 3.

---

## Layer 3 — Dictionary lookup (normalization)

Layer 3 does **not** re-read the CV. It takes each skill name from Layer 2 and looks it up in `Master_Skills_Dictionary.csv`.

### Example 1 — Python (direct ESCO)

```
Layer 2:  skill_name = "Python"
Layer 3:  esco_uri = http://data.europa.eu/esco/skill/ccd0a1d9-afda-43d9-b901-96344886e14d
          match_type = "esco"
          matching_uri = same as esco_uri
```

### Example 2 — Django (local term → close match)

```
Layer 2:  skill_name = "Django"
Layer 3:  esco_uri = null  (source: ujuzi_local)
          close_match_esco_uri = .../8c88d336-c249-4537-b26e-d679a85c4b9b
          close_match_label = "Ajax Framework"
          match_type = "close_match"
          matching_uri = close_match URI
```

### Example 3 — M-Pesa (manual close match)

```
Layer 2:  skill_name = "M-Pesa"  (PhraseMatcher on "M-Pesa")
Layer 3:  close_match → "process payments"
          matching_uri = .../bdcac0c8-b77a-4640-9eaf-c0cf3efd1e23
          match_type = "close_match"
```

(M-Pesa has a curated override in esco_close_match.py because SBERT alone might miss it.)

### Example 4 — Leadership (implicit → ESCO)

```
Layer 2:  skill_name = "Leadership"  (Rule: "Led cross-functional team")
Layer 3:  esco_uri = .../75d8e5d9-bef3-418b-9011-01bff9f27207  ("lead others")
          match_type = "esco"
```

### Example 5 — DevOps (SBERT explicit → direct ESCO)

```
Layer 2:  skill_name = "DevOps"  (SBERT on summary line, confidence 0.42)
Layer 3:  esco_uri = .../f0de4973-0a70-4644-8fd4-3a97080476f4
          match_type = "esco"
```

---

## Layer 4 — skills_for_matching

**Rule:** Include skill if and only if `matching_uri` is not null.

On this CV:
- **total_skills:** 50
- **esco_matched_count:** 23 (direct ESCO URI in dictionary)
- **close_match_count:** 27 (local/brand term linked to nearest ESCO)
- **unmatched_count:** 0 (every skill got a URI)

**Sample entries sent to Component 2:**

| skill_name | match_type | ESCO concept (label) |
|------------|------------|----------------------|
| Python | esco | Python (programming language) |
| PostgreSQL | esco | PostgreSQL |
| Agile | esco | Agile development |
| Django | close_match | Ajax Framework (nearest ESCO) |
| AWS | close_match | do cloud refactoring |
| Docker | close_match | automate cloud tasks |
| M-Pesa | close_match | process payments |
| Leadership | esco | lead others |
| data engineering | esco | (from ETL rule) |
| cyber security | esco | (from CBK compliance rule) |

Full list: 50 rows in `skills_for_matching` — see `docs/sample_cv_trace.json`.

---

## What Component 2 receives

When you click **Match careers**, the UI POSTs:

```json
{
  "skills_for_matching": [
    { "skill_name": "Python", "matching_uri": "http://data.europa.eu/esco/skill/ccd0a1d9-...", "match_type": "esco" },
    { "skill_name": "Django", "matching_uri": "http://data.europa.eu/esco/skill/8c88d336-...", "match_type": "close_match" },
    ...
  ],
  "top_n": 5,
  "pipeline_id": "UJUZI-..."
}
```

Component 2:
1. Keeps only URIs that exist in its IT graph (some may be dropped)
2. **Phase 1:** expands profile (adds broader parent skills)
3. **Phase 2:** ranks jobs by weighted Jaccard match

---

## End-to-end trace (one bullet)

**CV bullet:**
> Built Python ETL pipelines processing 3M+ daily M-Pesa transactions

| Step | Output |
|------|--------|
| Layer 1 | PII already redacted; text unchanged for this bullet |
| Layer 2 explicit | **Python** (PhraseMatcher), **M-Pesa** (PhraseMatcher) |
| Layer 2 implicit | **data engineering** (Rule fires on "ETL") |
| Layer 3 Python | matching_uri → ESCO Python skill (esco) |
| Layer 3 M-Pesa | matching_uri → process payments (close_match) |
| Layer 3 data engineering | matching_uri → ESCO data engineering (esco) |
| Layer 4 | All three appear in skills_for_matching |
| Component 2 | All three URIs used for job ranking |

---

## How to reproduce

1. Start backend: `py -3.9 -m uvicorn backend:app --reload --port 8000`
2. Open http://127.0.0.1:8000/
3. Click **Load sample CV** → **Analyze Candidate CV**
4. Compare Steps 2, 3, 4 in the UI with this document

Raw trace JSON: `docs/sample_cv_trace.json`

---

*Ujuzi Graph Component 1 — Sample CV Walkthrough*
