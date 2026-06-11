# Training scripts

Fine-tune the **BERT skill NER** model used in Layer 2.

| Step | Command |
|------|---------|
| 1. Read the guide | [docs/Fine_Tuning_Guide.md](../docs/Fine_Tuning_Guide.md) |
| 2. Install base DistilBERT | `..\install_bert_ner.ps1` |
| 3. Generate data | `py -3.9 training\generate_ner_dataset.py` |
| 4. Train | `py -3.9 training\train_skill_ner.py` |
| 5. Verify | `py -3.9 training\verify_ner_model.py` |

Output model: `models/skill-ner/` (loaded automatically by `/nlpengine/`).
