import os
import numpy as np
import pandas as pd
from dataclasses import dataclass

import torch
from datasets import Dataset
from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification,
    TrainingArguments,
    Trainer
)
from sklearn.metrics import accuracy_score, f1_score

LABELS = ["very_negative", "negative", "neutral", "positive", "very_positive"]
label2id = {l:i for i,l in enumerate(LABELS)}
id2label = {i:l for l,i in label2id.items()}

def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    return {
        "accuracy": accuracy_score(labels, preds),
        "f1_macro": f1_score(labels, preds, average="macro"),
    }

def load_csv_dataset(train_path: str, val_path: str):
    # CSV columns required: text,label  (label can be string from LABELS or int 0..4)
    tr = pd.read_csv(train_path)
    va = pd.read_csv(val_path)

    def norm_label(x):
        if isinstance(x, str):
            x = x.strip()
            if x in label2id:
                return label2id[x]
        return int(x)

    tr["label"] = tr["label"].apply(norm_label)
    va["label"] = va["label"].apply(norm_label)

    return Dataset.from_pandas(tr[["text","label"]]), Dataset.from_pandas(va[["text","label"]])

def main():
    base_model = os.environ.get("BASE_MODEL", "bert-base-multilingual-cased")
    train_csv = os.environ.get("TRAIN_CSV", r"train\train.csv")
    val_csv = os.environ.get("VAL_CSV", r"train\val.csv")
    out_dir = os.environ.get("OUT_DIR", r"spark_job\model_sentiment")

    print("Base model:", base_model)
    print("Train CSV:", train_csv)
    print("Val CSV:", val_csv)
    print("Out dir:", out_dir)

    tokenizer = AutoTokenizer.from_pretrained(base_model)
    model = AutoModelForSequenceClassification.from_pretrained(
        base_model,
        num_labels=5,
        label2id=label2id,
        id2label=id2label
    )

    train_ds, val_ds = load_csv_dataset(train_csv, val_csv)

    def tok(batch):
        return tokenizer(batch["text"], truncation=True, padding="max_length", max_length=192)

    train_ds = train_ds.map(tok, batched=True)
    val_ds   = val_ds.map(tok, batched=True)

    train_ds.set_format(type="torch", columns=["input_ids","attention_mask","label"])
    val_ds.set_format(type="torch", columns=["input_ids","attention_mask","label"])

    args = TrainingArguments(
        output_dir="train_out",
        learning_rate=2e-5,
        per_device_train_batch_size=8,
        per_device_eval_batch_size=16,
        num_train_epochs=2,
        weight_decay=0.01,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="f1_macro",
        logging_steps=50,
        fp16=False,
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        tokenizer=tokenizer,
        compute_metrics=compute_metrics
    )

    trainer.train()

    os.makedirs(out_dir, exist_ok=True)
    trainer.model.save_pretrained(out_dir)
    tokenizer.save_pretrained(out_dir)
    print("Saved to:", out_dir)

if __name__ == "__main__":
    main()
