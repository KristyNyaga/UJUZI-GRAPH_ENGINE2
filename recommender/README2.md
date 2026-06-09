# Ujuzi Recommender App

Django app for the Ujuzi career recommendation engine. It combines a **graph-based matching backend** (Phases 1–3) with a **Bootstrap 5 frontend** for resume scanning, skill expansion, job discovery, and upskilling pathways.

---

## Frontend Overview

The frontend was added as a Django Templates + Bootstrap 5 + custom CSS layer on top of the existing `services.py` graph engine.

### User flow

1. **Register / Login** — Django auth linked to a `JobSeeker` profile
2. **Dashboard** — paste CV text or upload a `.txt` resume
3. **NLP extraction** — keyword-based stub maps text → ESCO skill URIs
4. **Skill expansion** — `process_and_save_resume()` infers broader skills via the ESCO graph
5. **Skills result** — explicit vs implicit skills, auto-saved to a resume profile
6. **Explore Jobs** — top 5 matches with match % and missing skills
7. **Discover Jobs** — pick a role → match %, gaps, and upskilling pathway
8. **Resume Manager** — rename, delete, and reopen saved profiles

### Tech stack

| Layer | Technology |
|-------|------------|
| Templates | Django Templates |
| UI framework | Bootstrap 5.3 (CDN) |
| Icons | Bootstrap Icons |
| Styling | Custom CSS (`static/recommender/css/style.css`) |
| Interactivity | Vanilla JS (`static/recommender/js/main.js`) |
| Auth | `django.contrib.auth` + `JobSeeker.auth_user` link |
| Palette | Blue (`#1a56db`) and white |

### URL routes

| Route | View | Description |
|-------|------|-------------|
| `/` | `dashboard` | Main dashboard |
| `/register/` | `register` | Create account |
| `/login/` | `LoginView` | Sign in |
| `/logout/` | `LogoutView` | Sign out |
| `/scan/` | `scan_resume` | POST — run NLP + expansion |
| `/resume/<uuid>/skills/` | `skills_result` | Skill profile page |
| `/resume/<uuid>/explore/` | `explore_jobs` | Top 5 job matches |
| `/resume/<uuid>/discover/` | `discover_jobs` | Target job + pathway |
| `/resumes/` | `resume_manager` | Manage profiles |
| `/resumes/<uuid>/rename/` | `rename_resume` | POST — rename profile |
| `/resumes/<uuid>/delete/` | `delete_resume` | POST — delete profile |

---

## File-by-File Change Log

Every file in `recommender/` is listed below. **New** files were created for the frontend. **Modified** files were changed from the original graph-engine-only version. **Unchanged** files were left as-is.

---

### New files

#### `urls.py`
- **Status:** New
- **Purpose:** App-level URL routing for all frontend pages
- **Contents:** Maps 11 routes to views; wires Django `LoginView` with custom `LoginForm` and template

#### `forms.py`
- **Status:** New
- **Purpose:** Django form classes for the UI
- **Classes:**
  - `RegisterForm` — extends `UserCreationForm` with first/last name and email; Bootstrap `form-control` classes
  - `LoginForm` — extends `AuthenticationForm` with Bootstrap styling
  - `ResumeScanForm` — CV text, file upload, optional profile title; validates that at least one input is provided
  - `RenameResumeForm` — profile rename in Resume Manager modal

#### `nlp_service.py`
- **Status:** New
- **Purpose:** Phase 0 NLP stub (replace with production pipeline later)
- **Functions:**
  - `extract_text_from_upload()` — reads `.txt` uploads; returns `None` for PDF/DOCX (not yet supported)
  - `extract_skills_from_text()` — keyword matching against `EscoSkill.preferred_label` using a `KEYWORD_HINTS` map and token scan
- **Output:** `list[str]` of ESCO skill URIs passed to `process_and_save_resume()`

#### `utils.py`
- **Status:** New
- **Purpose:** Shared helpers for views and templates
- **Functions:**
  - `get_job_seeker()` — resolves `request.user` → `JobSeeker`
  - `job_seeker_required` — decorator; redirects to logout if no linked profile
  - `get_user_resume()` — fetches resume scoped to the current user
  - `uri_labels()` — batch URI → human-readable label lookup
  - `enrich_missing_skills()` — adds `missing_skills` list with labels to job dicts
  - `enrich_learning_paths()` — adds `target_label` and `stepping_stones` to pathway dicts

#### `views.py`
- **Status:** Modified (was empty stub)
- **Purpose:** All frontend request handlers
- **Views:**
  - `register` — creates `User` + linked `JobSeeker`, logs in, redirects to dashboard
  - `dashboard` — scan form, last-scan summary card, profile count
  - `scan_resume` — NLP extract → `process_and_save_resume()` → save scan metadata on `Resume`
  - `skills_result` — splits `ResumeSkill` rows into explicit / implicit lists
  - `explore_jobs` — calls `rank_jobs_and_find_gaps(top_n=5)`, enriches missing skill labels
  - `discover_jobs` — job dropdown (50 occupations), calls `evaluate_specific_job()` + `calculate_learning_paths()`
  - `resume_manager` — lists all user profiles
  - `rename_resume` — POST handler for profile rename
  - `delete_resume` — POST handler for profile deletion

#### `templates/recommender/base.html`
- **Status:** New
- **Purpose:** Base layout for all authenticated pages
- **Features:** Bootstrap 5 navbar (Dashboard, Resume Manager, Logout), flash messages, footer, static CSS/JS includes

#### `templates/recommender/login.html`
- **Status:** New
- **Purpose:** Login page extending `base.html` with centered auth card

#### `templates/recommender/register.html`
- **Status:** New
- **Purpose:** Registration page with name, email, username, password fields

#### `templates/recommender/dashboard.html`
- **Status:** New
- **Purpose:** Main dashboard
- **Features:**
  - Tabbed CV paste / file upload form
  - Scan & Expand Skills submit button
  - Last Resume Scan card (date, explicit/implicit/total counts, snippet, quick links)
  - Saved profiles count with link to Resume Manager

#### `templates/recommender/skills_result.html`
- **Status:** New
- **Purpose:** Post-scan skills display
- **Features:** Explicit and implicit skill badge clouds; Explore Jobs and Discover Jobs action cards

#### `templates/recommender/explore_jobs.html`
- **Status:** New
- **Purpose:** Top 5 job matches
- **Features:** Rank badge, match % circle (color-coded), matched/total counts, missing skill badges

#### `templates/recommender/discover_jobs.html`
- **Status:** New
- **Purpose:** Target job evaluation
- **Features:** Job dropdown with auto-submit on change, match score, missing skills, upskilling pathway with numbered stepping stones and cognitive cost

#### `templates/recommender/resume_manager.html`
- **Status:** New
- **Purpose:** Profile management
- **Features:** Profile cards with scan stats, View/Explore/Discover links, rename modal, delete with confirmation

#### `static/recommender/css/style.css`
- **Status:** New
- **Purpose:** Custom theme on top of Bootstrap
- **Highlights:**
  - CSS variables for blue palette (`--ujuzi-primary`, etc.)
  - Navbar gradient, card styles, auth page layout
  - Skill badges (explicit, implicit, missing)
  - Match score circles (high/mid/low color bands)
  - Pathway step markers, stat pills, responsive tweaks

#### `static/recommender/js/main.js`
- **Status:** New
- **Purpose:** Light client-side behavior
- **Features:**
  - Scan button loading spinner on submit
  - Rename modal: sets form action and pre-fills title from `data-*` attributes
  - Discover job dropdown auto-submits on selection change

#### `migrations/0002_jobseeker_auth_user_resume_scan_fields.py`
- **Status:** New
- **Purpose:** Database migration for frontend-related model fields
- **Adds:**
  - `JobSeeker.auth_user` — `OneToOneField` to Django `User`
  - `Resume.scanned_at` — `DateTimeField`
  - `Resume.explicit_skill_count` — `PositiveIntegerField`
  - `Resume.inferred_skill_count` — `PositiveIntegerField`
  - `Resume.cv_snippet` — `CharField(300)`

---

### Modified files

#### `models.py`
- **Status:** Modified
- **Changes:**
  - Added `from django.conf import settings`
  - **`JobSeeker`:** added `auth_user` `OneToOneField` to `AUTH_USER_MODEL`; removed commented-out `password_hash` / `current_session_id` fields from active code
  - **`Resume`:** added `scanned_at`, `explicit_skill_count`, `inferred_skill_count`, `cv_snippet`; added `total_skill_count` property
  - **Unchanged:** `EscoSkill`, `EscoOccupation`, `ResumeSkill`, `OccupationRequirement`, `SkillHierarchy`

#### `admin.py`
- **Status:** Modified (was empty)
- **Changes:** Registered all models with list displays and search/filter where useful:
  - `JobSeekerAdmin`, `ResumeAdmin`, `ResumeSkillAdmin`, `EscoSkillAdmin`, `EscoOccupationAdmin`
  - `OccupationRequirement`, `SkillHierarchy` registered with defaults

#### `views.py`
- **Status:** Modified (see New files section above for full detail)

---

### Unchanged files (pre-existing backend)

These files were **not modified** during the frontend build. They power the graph engine and data pipeline.

| File | Role |
|------|------|
| `services.py` | Phase 1–3 algorithms: `expand_user_profile`, `process_and_save_resume`, `rank_jobs_and_find_gaps`, `evaluate_specific_job`, `calculate_learning_paths` |
| `graph_builder.py` | Loads ESCO taxonomy from PostgreSQL into NetworkX `ACTIVE_GRAPH` |
| `apps.py` | Auto-calls `build_memory_graph()` on `runserver` |
| `tests.py` | Empty test stub |
| `migrations/0001_initial.py` | Original schema migration |
| `management/commands/load_graph.py` | CSV → PostgreSQL ETL |
| `management/commands/test_*.py` | CLI test harnesses for Phases 1–3 |
| `management/commands/audit_*.py` | Data auditing tools |
| `management/commands/generate_*.py` | Golden dataset generators |
| `management/commands/diagnose_uri.py` | URI/graph diagnostics |

---

### Parent project changes (outside `recommender/`)

These files live in `myproject/` but were updated to wire the frontend:

#### `myproject/urls.py`
- Added `path('', include('recommender.urls'))` so app routes are served at the site root

#### `myproject/settings.py`
- Added `LOGIN_URL = 'login'`
- Added `LOGIN_REDIRECT_URL = 'dashboard'`
- Added `LOGOUT_REDIRECT_URL = 'login'`
- Added `MESSAGE_TAGS` mapping Django `ERROR` → Bootstrap `danger` alert class

---

## Running the App

From the parent project directory:

```bash
python manage.py migrate
python manage.py load_graph        # first-time only — requires PostgreSQL + CSV data
python manage.py runserver
```

Open `http://127.0.0.1:8000/`, register an account, and paste CV text with technical keywords (e.g. Python, Django, PostgreSQL, Docker).

---

## Backend Integration Reference

The graph engine contract is unchanged. The frontend calls the same service functions documented below.

### Architecture

| Phase | Responsibility | Location |
|-------|----------------|----------|
| Phase 0 | NLP — resume text → ESCO URIs | `nlp_service.py` (stub; replace for production) |
| Phase 1 | Skill expansion (k=1 transitive closure) | `services.py` → `process_and_save_resume()` |
| Phase 2A | Exploratory job ranking | `services.py` → `rank_jobs_and_find_gaps()` |
| Phase 2B | Target job evaluation | `services.py` → `evaluate_specific_job()` |
| Phase 3 | Upskilling pathway (Dijkstra) | `services.py` → `calculate_learning_paths()` |

### Integration handshake

```python
# Phase 0 → Phase 1
explicit_uris = extract_skills_from_text(cv_text)
result = process_and_save_resume(resume_id, explicit_uris)

# Phase 2A
top_jobs = rank_jobs_and_find_gaps(resume_id, top_n=5)

# Phase 2B + Phase 3
evaluation = evaluate_specific_job(resume_id, job_uri)
paths = calculate_learning_paths(
    evaluation['user_skill_uris'],
    evaluation['missing_skill_uris'],
)
```

### Database setup (first-time)

1. Configure PostgreSQL in `myproject/settings.py`
2. `python manage.py migrate`
3. `python manage.py load_graph` — ingests ESCO CSVs into PostgreSQL

---

## Replacing the NLP Stub

`nlp_service.py` is a placeholder. To plug in a production NLP pipeline:

1. Implement resume parsing in `extract_text_from_upload()` for PDF/DOCX
2. Replace `extract_skills_from_text()` with your ESCO URI mapper
3. Keep the return type as `list[str]` of skill URIs — no other frontend changes needed

---

## Directory tree (after frontend build)

```
recommender/
├── admin.py                          [modified]
├── apps.py                           [unchanged]
├── forms.py                          [new]
├── graph_builder.py                  [unchanged]
├── models.py                         [modified]
├── nlp_service.py                    [new]
├── services.py                       [unchanged]
├── tests.py                          [unchanged]
├── urls.py                           [new]
├── utils.py                          [new]
├── views.py                          [modified]
├── README.md                         [this file]
├── migrations/
│   ├── 0001_initial.py               [unchanged]
│   └── 0002_jobseeker_auth_user_resume_scan_fields.py  [new]
├── management/commands/              [unchanged]
├── static/recommender/
│   ├── css/style.css                 [new]
│   └── js/main.js                    [new]
└── templates/recommender/
    ├── base.html                     [new]
    ├── login.html                    [new]
    ├── register.html                 [new]
    ├── dashboard.html                [new]
    ├── skills_result.html            [new]
    ├── explore_jobs.html             [new]
    ├── discover_jobs.html            [new]
    └── resume_manager.html           [new]
```
