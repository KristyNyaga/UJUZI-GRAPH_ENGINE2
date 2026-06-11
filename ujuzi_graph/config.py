"""Central paths for the UjuziGraph project."""
from __future__ import annotations

from pathlib import Path

# ujuzi_graph/config.py -> project root
PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"
ESCO_DIR = DATA_DIR / "esco_data"
MODELS_DIR = PROJECT_ROOT / "models"
CACHE_DIR = MODELS_DIR / ".cache"
FRONTEND_DIR = PROJECT_ROOT / "frontend"
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
TRAINING_DIR = PROJECT_ROOT / "training"

LEGACY_SKILLS_PROTOTYPE = DATA_DIR / "legacy_master_skills_prototype.csv"

MASTER_SKILLS_DICTIONARY = DATA_DIR / "Master_Skills_Dictionary.csv"

SBERT_MODEL_DIR = MODELS_DIR / "all-MiniLM-L6-v2"
NER_MODEL_DIR = MODELS_DIR / "skill-ner"
BLANK_SPACY_MODEL_DIR = MODELS_DIR / "en_blank"
EMBEDDING_CACHE = CACHE_DIR / "esco_close_match_embeddings.pkl"
