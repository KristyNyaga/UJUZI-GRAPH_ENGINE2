# ML model weights

**Use real folders here — not Windows junctions/symlinks** to other projects.
Broken links crash `runserver` autoreload with `FileNotFoundError`.

## Folder layout

| Path | Required | Purpose |
|------|----------|---------|
| `all-MiniLM-L6-v2/` | Yes | SBERT semantic skill matching (`config.json` + weights) |
| `skill-ner/` | No | Fine-tuned BERT NER for skill spans (Layer 2) |
| `distilbert-base-uncased/` | For training only | Base model before fine-tuning `skill-ner` |
| `en_blank/` | Auto-created | Blank spaCy fallback when `en_core_web_sm` missing (Layer 1) |
| `.cache/` | Auto-created | ESCO close-match embedding cache |

**Not in this folder:** spaCy `en_core_web_sm` — installed via pip into Python (see `install_spacy_model.ps1`).

## Install scripts (project root)

| Script | What it does |
|--------|----------------|
| `install_spacy_model.ps1` | Download/install spaCy `en_core_web_sm` (SSL workarounds) |
| `setup_presidio.ps1` | Presidio + spaCy full Layer 1 setup |
| `install_sbert.ps1` | `pip install sentence-transformers torch` |
| `install_sbert_model.ps1` | SBERT weights into `all-MiniLM-L6-v2/` |
| `install_bert_ner.ps1` | DistilBERT base + `skill-ner` setup guide |
| `scripts/install_models.ps1` | Run all of the above in one go |

## Quick restore

```powershell
cd C:\Users\dell\Desktop\MyUjuziGraph
.\scripts\restore_models.ps1
```

Copies from `..\ujuzi-graph\models\` if that backup still exists.

## Manual SBERT copy

```powershell
robocopy "..\ujuzi-graph\models\all-MiniLM-L6-v2" "models\all-MiniLM-L6-v2" /E
```

## Verify

```powershell
.\install_sbert_model.ps1
py -3.9 -c "import spacy; print('en_core_web_sm' in spacy.util.get_installed_models())"
```
