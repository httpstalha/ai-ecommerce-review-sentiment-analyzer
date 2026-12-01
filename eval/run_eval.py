"""Offline evaluation: run the lexicon analyzer over the labeled review
set and report accuracy, per-class precision/recall/F1, and the confusion
matrix. Writes eval/results.json (a generated artifact, not uploaded).
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sentiment import analyze  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LABELED = ROOT / "data" / "labeled_eval.csv"
OUT = ROOT / "eval" / "results.json"

LABELS = ["positive", "neutral", "negative"]


def main() -> int:
    rows: list[tuple[str, str]] = []
    with open(LABELED, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append((row["text"], row["label"]))

    confusion: dict[str, Counter] = {label: Counter() for label in LABELS}
    correct = 0
    errors: list[dict] = []
    for text, gold in rows:
        pred = analyze(text).label
        confusion[gold][pred] += 1
        if pred == gold:
            correct += 1
        else:
            errors.append({"text": text, "gold": gold, "predicted": pred})

    accuracy = correct / len(rows) if rows else 0.0

    per_class: dict[str, dict] = {}
    for label in LABELS:
        tp = confusion[label][label]
        fp = sum(confusion[other][label] for other in LABELS if other != label)
        fn = sum(confusion[label][other] for other in LABELS if other != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {
            "support": sum(confusion[label].values()),
            "precision": round(precision, 3),
            "recall": round(recall, 3),
            "f1": round(f1, 3),
        }

    macro_f1 = round(sum(v["f1"] for v in per_class.values()) / len(LABELS), 3)

    results = {
        "dataset": "data/labeled_eval.csv",
        "n_reviews": len(rows),
        "accuracy": round(accuracy, 3),
        "macro_f1": macro_f1,
        "per_class": per_class,
        "confusion": {label: dict(confusion[label]) for label in LABELS},
        "errors": errors,
    }
    OUT.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print(f"Evaluated {len(rows)} labeled reviews")
    print(f"Accuracy: {accuracy:.1%}  Macro-F1: {macro_f1:.3f}")
    for label in LABELS:
        m = per_class[label]
        print(f"  {label:9s} P={m['precision']:.2f} R={m['recall']:.2f} F1={m['f1']:.2f} (n={m['support']})")
    if errors:
        print(f"{len(errors)} misclassified:")
        for e in errors:
            print(f"  [{e['gold']} -> {e['predicted']}] {e['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
