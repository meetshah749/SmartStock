"""Frozen-model benchmark on original human-labelled SEntFiN; never invent labels."""

import argparse
import ast
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

from smartstock_ml.sentiment_evaluation import evaluate


def prepare(csv_path, per_class=100):
    groups = {label: [] for label in ["negative", "neutral", "positive"]}
    rejected = Counter()
    seen = set()
    with Path(csv_path).open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            try:
                labels = ast.literal_eval(row["Decisions"])
                if (
                    not isinstance(labels, dict)
                    or not labels
                    or not all(isinstance(k, str) and v in groups for k, v in labels.items())
                ):
                    raise ValueError("Invalid annotation")
            except (ValueError, SyntaxError, KeyError):
                rejected["malformed_annotation"] += 1
                continue
            if len(set(labels.values())) != 1:
                rejected["conflicting_entity_labels"] += 1
                continue
            text = " ".join(row["Title"].split())
            digest = hashlib.sha256(text.casefold().encode()).hexdigest()
            if digest in seen:
                rejected["duplicate_headline"] += 1
                continue
            seen.add(digest)
            label = next(iter(labels.values()))
            groups[label].append(
                {
                    "text": text,
                    "label": label,
                    "original_source_id": row["S No."],
                    "original_annotation": row["Decisions"],
                    "entities": list(labels),
                    "sha256": digest,
                }
            )
    selected = []
    for label, rows in groups.items():
        if len(rows) < per_class:
            raise ValueError("Insufficient human-labelled class support")
        selected.extend(sorted(rows, key=lambda row: row["sha256"])[:per_class])
    return (
        sorted(selected, key=lambda row: row["sha256"]),
        dict(rejected),
        {key: len(value) for key, value in groups.items()},
    )


def run(csv_path, model_path, revision, output, per_class=100):
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    torch.set_num_threads(2)
    records, rejected, population = prepare(csv_path, per_class)
    tokenizer = AutoTokenizer.from_pretrained(
        model_path, local_files_only=True, trust_remote_code=False
    )
    model = AutoModelForSequenceClassification.from_pretrained(
        model_path, local_files_only=True, trust_remote_code=False, use_safetensors=True
    )
    model.eval()
    predictions = {}
    for start in range(0, len(records), 16):
        batch = records[start : start + 16]
        inputs = tokenizer(
            [row["text"] for row in batch],
            padding=True,
            truncation=True,
            max_length=128,
            return_tensors="pt",
        )
        with torch.inference_mode():
            probabilities = model(**inputs).logits.softmax(-1).tolist()
        for row, scores in zip(batch, probabilities):
            predictions[row["text"]] = {
                model.config.id2label[index].lower(): float(score)
                for index, score in enumerate(scores)
            }
        print(
            f"Evaluated {min(start + 16, len(records))}/{len(records)} human-labelled headlines",
            flush=True,
        )
    provenance = json.loads(Path(csv_path).with_name("provenance.json").read_text())
    result = evaluate(
        records,
        lambda text: predictions[text],
        dataset_version="SEntFiN1.0@" + provenance["revision"],
        is_fixture=False,
        model_revision=revision,
    )
    result.update(
        {
            "dataset_source": provenance["source"],
            "dataset_sha256": provenance["csv_sha256"],
            "annotation_source": "Original published human entity annotations; no LLM/pseudo/manual-invented labels",
            "sampling": "Deterministic SHA256 order,100 per class by default; only unanimous entity sentiment per headline; duplicates removed",
            "population_class_support": population,
            "excluded": rejected,
            "selected_class_support": dict(Counter(row["label"] for row in records)),
            "model_weights_sha256": hashlib.sha256(
                (Path(model_path) / "model.safetensors").read_bytes()
            ).hexdigest(),
            "evaluation_scope": "Frozen-model retrospective Indian financial-headline benchmark, no fine-tuning or threshold selection. Balanced sample is not natural sentiment prevalence. Conflicting entity headlines excluded: headline classifier does not establish per-entity sentiment. Historical benchmark does not certify current Indian-news quality or rule out undocumented pretraining overlap.",
            "notice": "Measured benchmark metrics, not fixture metrics or a guarantee of current news performance.",
        }
    )
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    output.with_name("labelled-evaluation.json").write_text(
        json.dumps(records, indent=2), encoding="utf-8"
    )
    output.with_name("predictions.json").write_text(
        json.dumps(predictions, indent=2), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                key: result[key]
                for key in [
                    "observations",
                    "balanced_accuracy",
                    "macro_f1",
                    "log_loss",
                    "confusion_matrix",
                ]
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--model-path", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.csv, args.model_path, args.revision, args.output)
