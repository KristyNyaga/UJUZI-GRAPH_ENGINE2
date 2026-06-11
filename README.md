# UJUZI Graph Engine — Component 1

**Repository:** [KristyNyaga/UJUZI-GRAPH_ENGINE2](https://github.com/KristyNyaga/UJUZI-GRAPH_ENGINE2)  
**Branch:** `component_1` — CV pipeline (PII redaction → hybrid skill extraction → ESCO normalization → JSON profile)

Unified Django project with two apps:

| App | Role |
|-----|------|
| **cv_pipeline** | Component 1 — CV upload, `/nlpengine/` dashboard, `/process-cv` API |
| **recommender** | Component 2 — career graph, job ranking, skill gaps |
| **ujuzi_graph** | Shared ML engine (Presidio, PhraseMatcher, SBERT, taxonomy) |

## Project structure

```
MyUjuziGraph/
  manage.py
  myproject/              # Django settings, urls
  cv_pipeline/            # Component 1 API + nlpengine UI
  recommender/            # Component 2 career engine
  ujuzi_graph/            # Shared NLP services
  data/                   # Skills dictionary + career graph CSVs
  models/                 # ML weights (gitignored — install locally)
  index.html              # NLP dashboard source
  install_*.ps1           # Model install scripts (project root)
  scripts/                # install_models.ps1, benchmarks, data tools
  tests/  docs/
```

## Prerequisites

- **Python 3.9** (use `py -3.9` — default `py` may lack Django)
- **PostgreSQL** (for recommender / career graph)
- ML models downloaded locally (not in git — see `models/README.md`)

## Setup

```powershell
git clone -b component_1 https://github.com/KristyNyaga/UJUZI-GRAPH_ENGINE2.git
cd UJUZI-GRAPH_ENGINE2

py -3.9 -m venv .venv
.venv\Scripts\activate
.\scripts\install_models.ps1
```

Copy environment variables (optional):

```powershell
copy .env.example .env
```

PostgreSQL running, then:

```powershell
py -3.9 manage.py migrate
py -3.9 manage.py load_graph
py -3.9 manage.py runserver 8001
```

## URLs (default port 8001)

| URL | Description |
|-----|-------------|
| http://127.0.0.1:8001/nlpengine/ | Component 1 — CV pipeline dashboard |
| http://127.0.0.1:8001/process-cv | Component 1 — pipeline API |
| http://127.0.0.1:8001/career/ | Component 2 — career UI |
| http://127.0.0.1:8001/health | Service health check |

## Install scripts

| Script | Purpose |
|--------|---------|
| `scripts/install_models.ps1` | Full ML setup (all steps) |
| `setup_presidio.ps1` | Presidio + spaCy (Layer 1) |
| `install_spacy_model.ps1` | spaCy `en_core_web_sm` (SSL workarounds) |
| `install_sbert.ps1` | pip: sentence-transformers + torch |
| `install_sbert_model.ps1` | SBERT weights → `models/all-MiniLM-L6-v2/` |
| `install_bert_ner.ps1` | Optional BERT NER setup |

## Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DJANGO_SECRET_KEY` | (dev key in settings) | Django secret |
| `UJUZI_DB_PASSWORD` | `adminpass` | PostgreSQL password |
| `UJUZI_WARMUP` | `true` | Pre-load ML models on startup |
| `UJUZI_USE_PRESIDIO` | `true` | Presidio PII vs regex fallback |
| `UJUZI_EXTRACTION_MODE` | `fast` | Taxonomy size for Layer 2 |

See `.env.example` for the full list.

## What is not in git

Large or machine-specific files are **gitignored**:

- `models/all-MiniLM-L6-v2/`, `models/skill-ner/`, `*.whl`
- `.venv/`, `.env`, `db.sqlite3`
- `data/esco_data/` (raw ESCO dumps; built dictionary is committed)

After clone, run `.\scripts\install_models.ps1` or follow `models/README.md`.

## Push to GitHub (`component_1`)

> **Important:** Initialize git **inside this project folder**, not on your Desktop.
> A Desktop-level git repo would try to commit unrelated files.

```powershell
cd C:\Users\dell\Desktop\MyUjuziGraph

git init
git remote add origin https://github.com/KristyNyaga/UJUZI-GRAPH_ENGINE2.git

git checkout -b component_1
git add .
git status
git commit -m "Add Component 1 CV pipeline (MyUjuziGraph)"
git push -u origin component_1
```

If the remote already has a `component_1` branch with history:

```powershell
git fetch origin component_1
git pull origin component_1 --rebase
git push -u origin component_1
```

## Component 1 pipeline

```
Raw CV → L1 PII (Presidio+spaCy) → L2 Hybrid (PhraseMatcher + SBERT + rules)
       → L3 Normalization (ESCO taxonomy) → L4 JSON skill profile
```

Layer 4 output feeds Component 2 via URI-matched `ResumeSkill` records (not raw JSON snapshot).

## License

Academic / project use — see repository owner for terms.
