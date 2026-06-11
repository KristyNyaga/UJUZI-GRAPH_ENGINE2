# Ujuzi: Core Recommendation Graph Engine

This branch contains the deterministic graph engine and matching algorithms for the Ujuzi career and learning path recommendation system. 

It handles Phase 1 (Transitive Closure / Profile Expansion), Phase 2 (Adamic/Adar Job Matching), and Phase 3 (Dijkstra Pathfinding). 

##  Architecture & The "Handshake"

The system is separated into logical phases. 
* **Phase 0 (NLP Extraction):** Upstream responsibility. Extracts raw text from resumes and maps them to valid ESCO URIs.
* **Phase 1-3 (Graph Engine):** This branch. Takes an array of ESCO URIs, infers foundational knowledge, matches the user to optimal jobs, and calculates learning paths.

**The Integration Contract:**
The Graph Engine expects the NLP layer to provide a clean Python `list` of explicit ESCO skill URIs (strings) and a target `resume_id`. The graph engine handles all database storage, inference, and algorithmic routing from there.

---

##  Core Directory Structure

For upstream integration, you only need to interact with a few core files in the `recommender/` directory:

* `models.py`: Contains the Django database schema (`EscoSkill`, `EscoOccupation`, `Resume`, etc.).
* `graph_builder.py`: The initialization script. This loads the strictly-directed ESCO taxonomy into a NetworkX `DiGraph` in RAM. It must be initialized before any routing occurs.
* **`services.py`**: **[Integration Target]** This is the algorithmic brain. It contains the exact functions you will call to hand off your extracted URIs.
* `management/commands/`: Contains pipeline tools and test scripts (e.g., `test_rank_jobs.py`).

---

##  Local Setup & Database Initialization (First-Time Only)

To test the integration locally, you need a populated copy of the ESCO graph in your local PostgreSQL database. We have an automated script that handles the entire ETL ingestion process.

**1. Configure Database:**
Ensure PostgreSQL is running on your machine. Create an empty database and update your Django `.env` (or `settings.py`) with your local DB credentials.

**2. Build the Schema:**
Run standard Django migrations to create the `EscoSkill`, `EscoOccupation`, and `Resume` tables.
```bash
python manage.py migrate

3. Ingest the Taxonomy Data:
Run the automated data loader. This script reads the raw ESCO CSVs from the /data directory and populates your Postgres database. You only need to run this once.

Bash
python manage.py load_graph
(Note: This ingestion may take a few minutes as it is writing thousands of nodes and taxonomical relationships to your database. Once it finishes, your local environment is permanently ready).

##  How to Integrate (Phase 0 -> Phase 1)

Once the NLP pipeline successfully maps a user's resume text to ESCO URIs, you will hand off the data using the `process_and_save_resume` function located in `services.py`.

### 1. The Handoff Code

```python
from recommender.services import process_and_save_resume
from recommender import graph_builder

# 1. Ensure the Graph Engine is booted into RAM (Run once on server startup)
if graph_builder.ACTIVE_GRAPH is None:
    graph_builder.build_memory_graph()

# 2. Your NLP Output (Example)
target_resume_id = "user-uuid-1234"
extracted_uris = [
    "[http://data.europa.eu/esco/skill/59ea80e1-463a-4dba-82c6-d0b6d577d532](http://data.europa.eu/esco/skill/59ea80e1-463a-4dba-82c6-d0b6d577d532)", 
    "[http://data.europa.eu/esco/skill/6a899482-8bcf-40ca-ae67-579a1cc467ab](http://data.europa.eu/esco/skill/6a899482-8bcf-40ca-ae67-579a1cc467ab)"
]

# 3. Execute the Handoff
# The engine will automatically run k=1 Transitive Closure, infer broader skills, 
# and save the complete V_user vector to the Postgres database.
result = process_and_save_resume(target_resume_id, extracted_uris)

print(result)
# Expected Output:
# {'status': 'success', 'resume_id': '...', 'explicit_count': 2, 'expanded_count': 7, 'inferred_skills_added': 5}

### 2. Fetching Recommendations (Phase 2 & 3)
After the resume is saved, you can immediately trigger the recommendation flows:
Python
from recommender.services import rank_jobs_and_find_gaps, calculate_learning_paths

# Get Top 5 Jobs based on Adamic/Adar scoring
top_jobs = rank_jobs_and_find_gaps(target_resume_id, top_n=5)

# If the user selects a job to pursue, route the learning path
# using the missing URIs returned by the rank_jobs function
learning_path = calculate_learning_paths(user_skill_uris, missing_skill_uris)

Testing Your NLP Output
You don't need to build a UI to test if your extracted URIs work with the graph.

Ensure your Postgres database is migrated and populated with the ESCO dataset.

Open recommender/management/commands/test_rank_jobs.py.

Paste your array of NLP-extracted URIs into the INPUT_SKILL_URIS variable.

Run the test:

Bash
python manage.py test_rank_jobs