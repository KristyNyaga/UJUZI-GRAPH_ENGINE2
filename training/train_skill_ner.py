"""
Fine-tune DistilBERT for skill NER (BIO: O, B-SKILL, I-SKILL).

Saves production model to models/skill-ner/ for bert_ner_extraction.py.

Usage (from project root):
    py -3.9 training/generate_ner_dataset.py
    py -3.9 training/train_skill_ner.py
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ujuzi_graph.config import MODELS_DIR, NER_MODEL_DIR, TRAINING_DIR

LABEL_LIST = ["O", "B-SKILL", "I-SKILL"]
LABEL2ID = {label: i for i, label in enumerate(LABEL_LIST)}
ID2LABEL = {i: label for label, i in LABEL2ID.items()}

DEFAULT_BASE = MODELS_DIR / "distilbert-base-uncased"
DEFAULT_TRAIN = TRAINING_DIR / "data" / "ner_train.json"
DEFAULT_EVAL = TRAINING_DIR / "data" / "ner_eval.json"


def _load_json(path: Path) -> list[dict]:
    if not path.is_file():
        raise SystemExit(f"Dataset not found: {path}\nRun: py -3.9 training/generate_ner_dataset.py")
    return json.loads(path.read_text(encoding="utf-8"))


def _align_labels(word_ids: list, ner_tags: list[int]) -> list[int]:
    """Map word-level BIO tags to subword tokens (-100 = ignore in loss)."""
    aligned: list[int] = []
    prev_word = None
    for word_id in word_ids:
        if word_id is None:
            aligned.append(-100)
        elif word_id != prev_word:
            aligned.append(ner_tags[word_id])
        else:
            aligned.append(-100)
        prev_word = word_id
    return aligned


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune DistilBERT skill NER")
    parser.add_argument("--base-model", type=Path, default=DEFAULT_BASE)
    parser.add_argument("--train", type=Path, default=DEFAULT_TRAIN)
    parser.add_argument("--eval", type=Path, default=DEFAULT_EVAL)
    parser.add_argument("--output", type=Path, default=NER_MODEL_DIR)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=5e-5)
    args = parser.parse_args()

    if not (args.base_model / "config.json").is_file():
        raise SystemExit(
            f"Base model missing at {args.base_model}\nRun: .\\install_bert_ner.ps1"
        )

    try:
        from datasets import Dataset
        from transformers import (
            AutoModelForTokenClassification,
            AutoTokenizer,
            DataCollatorForTokenClassification,
            Trainer,
            TrainingArguments,
        )
    except ImportError as exc:
        raise SystemExit(
            "Install training deps: py -3.9 -m pip install transformers datasets accelerate torch"
        ) from exc

    train_raw = _load_json(args.train)
    eval_raw = _load_json(args.eval)

    def to_numeric_tags(example: dict) -> dict:
        return {
            "tokens": example["tokens"],
            "ner_tags": [LABEL2ID[t] for t in example["ner_tags"]],
        }

    train_ds = Dataset.from_list([to_numeric_tags(ex) for ex in train_raw])
    eval_ds = Dataset.from_list([to_numeric_tags(ex) for ex in eval_raw])

    tokenizer = AutoTokenizer.from_pretrained(str(args.base_model))

    def tokenize_batch(batch):
        tokenized = tokenizer(
            batch["tokens"],
            is_split_into_words=True,
            truncation=True,
            max_length=128,
        )
        all_labels = []
        for i in range(len(batch["tokens"])):
            word_ids = tokenized.word_ids(batch_index=i)
            labels = _align_labels(word_ids, batch["ner_tags"][i])
            all_labels.append(labels)
        tokenized["labels"] = all_labels
        return tokenized

    train_tok = train_ds.map(tokenize_batch, batched=True, remove_columns=train_ds.column_names)
    eval_tok = eval_ds.map(tokenize_batch, batched=True, remove_columns=eval_ds.column_names)

    model = AutoModelForTokenClassification.from_pretrained(
        str(args.base_model),
        num_labels=len(LABEL_LIST),
        id2label=ID2LABEL,
        label2id=LABEL2ID,
    )

    args.output.mkdir(parents=True, exist_ok=True)
    training_args = TrainingArguments(
        output_dir=str(args.output / "checkpoints"),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        learning_rate=args.lr,
        weight_decay=0.01,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        logging_steps=20,
        report_to="none",
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_tok,
        eval_dataset=eval_tok,
        tokenizer=tokenizer,
        data_collator=DataCollatorForTokenClassification(tokenizer),
    )

    print(f"Training on {len(train_tok)} examples, evaluating on {len(eval_tok)}")
    print(f"Base: {args.base_model}")
    print(f"Output: {args.output}\n")

    trainer.train()
    metrics = trainer.evaluate()
    print("\nEval metrics:", metrics)

    trainer.save_model(str(args.output))
    tokenizer.save_pretrained(str(args.output))
    print(f"\nSaved fine-tuned model to {args.output}")
    print("Verify: py -3.9 training/verify_ner_model.py")


if __name__ == "__main__":
    main()
