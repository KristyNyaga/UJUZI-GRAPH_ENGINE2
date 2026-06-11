# Ujuzi Graph — Model Fine-Tuning Guide

This document explains **which models are fine-tuned in this project**, **which are used off-the-shelf**, and **how to run training yourself** for demos, thesis chapters, or deployment.

---

## 1. Big picture: three Layer 2 extractors

When you click **Analyze Candidate CV** on `/nlpengine/`, Layer 2 runs in order:

| Engine | Fine-tuned? | What it does |
|--------|-------------|--------------|
| **PhraseMatcher** (spaCy) | No | Matches dictionary phrases from `data/Master_Skills_Dictionary.csv` |
| **BERT NER** (DistilBERT) | **Yes — you train this** | Finds skill *spans* on lines PhraseMatcher missed |
| **SBERT** (MiniLM) | No (pre-trained) | Semantic match on remaining lines vs taxonomy labels |

Layer 1 (**Presidio + spaCy**) redacts PII before any of the above runs.

```
Raw CV
  → L1 Presidio (pre-trained NER for PII, not skill-tuned)
  → L2 PhraseMatcher (dictionary)
  → L2 BERT NER (fine-tuned skill-ner)     ← optional if model exists
  → L2 SBERT (pre-trained MiniLM)          ← optional if weights on disk
  → L3 Normalization → L4 Profile
```

**On your machine today:** only PhraseMatcher is active unless you install SBERT weights and/or train `skill-ner`.

Check live status:

```powershell
py -3.9 -c "from ujuzi_graph.services.sbert_extraction import sbert_status; from ujuzi_graph.services.bert_ner_extraction import bert_ner_status; print(sbert_status()); print(bert_ner_status())"
curl http://127.0.0.1:8001/health
```

---

## 2. What “fine-tuning” means here

**Fine-tuning** = start from a general language model and train it on **your labelled data** so it learns a new task.

| Model | Base checkpoint | Your task | Output folder |
|-------|-----------------|-----------|---------------|
| BERT NER | `distilbert-base-uncased` | Token classification: tag words as `SKILL` or not | `models/skill-ner/` |

We use **DistilBERT** (lighter than full BERT) for faster training and inference on a laptop.

**SBERT** (`all-MiniLM-L6-v2`) is **not** fine-tuned in this repo — you download the public sentence-transformers weights. Optional domain fine-tuning (skill–skill pairs) is possible but not implemented here.

**PhraseMatcher** is **not** a neural model — it is a spaCy phrase index over your taxonomy. “Training” = updating `Master_Skills_Dictionary.csv`.

---

## 3. BERT NER fine-tuning (step by step)

### 3.1 Prerequisites

```powershell
cd C:\Users\dell\Desktop\MyUjuziGraph

# Python packages
py -3.9 -m pip install transformers datasets accelerate torch

# Base model for training (not the same as runtime skill-ner)
.\install_bert_ner.ps1

# Taxonomy must exist
# data/Master_Skills_Dictionary.csv
```

### 3.2 Generate training data

The script builds synthetic CV-style sentences from your taxonomy and labels skill tokens (BIO tags: `B-SKILL`, `I-SKILL`, `O`).

```powershell
py -3.9 training\generate_ner_dataset.py
```

Outputs:

- `training/data/ner_train.json`
- `training/data/ner_eval.json`

You can tune size:

```powershell
py -3.9 training\generate_ner_dataset.py --max-skills 200 --sentences-per-skill 4
```

**For a real thesis:** replace or augment synthetic data with manually annotated CV lines (same JSON schema).

### 3.3 Train

```powershell
py -3.9 training\train_skill_ner.py
```

Defaults:

- Reads base model from `models/distilbert-base-uncased/`
- Writes fine-tuned model to `models/skill-ner/`
- 3 epochs, batch size 8 (reduce if GPU RAM is low)

Options:

```powershell
py -3.9 training\train_skill_ner.py --epochs 5 --batch-size 4 --output models\skill-ner
```

Training prints loss and token-level F1 on the eval split.

### 3.4 Verify

```powershell
py -3.9 training\verify_ner_model.py
py -3.9 tests\test_bert_ner.py
```

Restart Django so warm-up reloads the model:

```powershell
py -3.9 manage.py runserver 8001
```

Analyze a CV on `/nlpengine/` — Step 2 should show **BERT-NER** in `bert_method`, e.g.:

`PhraseMatcher (25) + BERT-NER (2) + SBERT (3)`

### 3.5 Enable at runtime

In `.env` (defaults are already on):

```env
UJUZI_USE_BERT_NER=true
UJUZI_NER_MIN_SCORE=0.75
```

---

## 4. SBERT setup (download, not fine-tune)

SBERT is **pre-trained** on general text. You only need weights on disk:

```powershell
.\install_sbert.ps1
.\install_sbert_model.ps1
```

```env
UJUZI_USE_SBERT=true
UJUZI_SBERT_THRESHOLD=0.38
```

Without `models/all-MiniLM-L6-v2/config.json`, SBERT stays **enabled but not ready**.

---

## 5. PhraseMatcher & taxonomy (dictionary “training”)

PhraseMatcher quality depends on `data/Master_Skills_Dictionary.csv`:

- `preferredLabel` — canonical skill name  
- `altLabels` — pipe-separated aliases (`python|py`)  
- `esco_uri` / `close_match_esco_uri` — used in Layer 3, not Layer 2 matching  

Rebuild dictionary (offline):

```powershell
py -3.9 scripts\build_master_skills_dictionary.py
```

`UJUZI_EXTRACTION_MODE=fast` uses a smaller phrase set for speed; `full` uses the entire dictionary.

---

## 6. Layer 1 — Presidio (optional custom recognizers)

Presidio uses **pre-trained** spaCy NER for persons, emails, phones, etc. The project does not ship a custom Presidio fine-tune script.

To **demo** PII behaviour:

```powershell
py -3.9 tests\test_pii_finetune.py
```

For Kenya-specific entities (KRA PIN, local org names), you would add [custom Presidio recognizers](https://microsoft.github.io/presidio/analyzer/adding_recognizers/) — that is recognizer configuration, not DistilBERT skill NER.

---

## 7. What to say in a presentation / thesis

**Short version**

> We use a **hybrid extraction stack**: a dictionary PhraseMatcher for high-precision hits, a **fine-tuned DistilBERT NER** to recover skill spans on unmatched lines, and a **pre-trained SBERT** for semantic grounding. Only the NER head is fine-tuned on synthetic CV sentences labelled with BIO skill tags; SBERT and Presidio use public checkpoints.

**Training objective (BERT NER)**

- Input: redacted CV line (tokens)  
- Output: per-token label `O`, `B-SKILL`, or `I-SKILL`  
- Loss: cross-entropy on token labels  
- Inference: predicted `SKILL` spans are mapped to `Master_Skills_Dictionary.csv`; unknown spans are dropped  

**Why fine-tune NER at all?**

PhraseMatcher misses paraphrases and noisy bullet wording. NER learns contextual boundaries (“proficient in **building REST APIs**”) while still grounding to the taxonomy at inference time.

---

## 8. File map

| Path | Purpose |
|------|---------|
| `docs/Fine_Tuning_Guide.md` | This guide |
| `training/generate_ner_dataset.py` | Build NER JSON from taxonomy |
| `training/train_skill_ner.py` | Fine-tune DistilBERT → `models/skill-ner/` |
| `training/verify_ner_model.py` | Quick inference smoke test |
| `install_bert_ner.ps1` | Download base DistilBERT |
| `models/distilbert-base-uncased/` | Base weights (training only) |
| `models/skill-ner/` | Fine-tuned runtime model |
| `ujuzi_graph/services/bert_ner_extraction.py` | Production inference |

---

## 9. Troubleshooting

| Problem | Fix |
|---------|-----|
| `skill-ner not found` | Run `train_skill_ner.py` or `.\scripts\restore_models.ps1` |
| `distilbert-base-uncased missing` | Run `.\install_bert_ner.ps1` |
| CUDA OOM | `train_skill_ner.py --batch-size 2` |
| NER never appears in UI | Check `bert_ner_ready()` and restart server |
| SBERT not ready | Run `install_sbert_model.ps1` |
| Training imports fail | Run from project root; use `py -3.9` |

---

## 10. One-command recap

```powershell
cd C:\Users\dell\Desktop\MyUjuziGraph
.\install_bert_ner.ps1
py -3.9 training\generate_ner_dataset.py
py -3.9 training\train_skill_ner.py
py -3.9 training\verify_ner_model.py
py -3.9 manage.py runserver 8001
```

Then open `/nlpengine/`, analyze a CV, and inspect Step 2 for **BERT-NER-Grounded** skills.
