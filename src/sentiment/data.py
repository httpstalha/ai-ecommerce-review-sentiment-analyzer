"""CSV loading for review files.

Expected columns: product_id, product_name, rating, text, date (optional).
Extra columns are ignored; rows with a missing/blank text are skipped.
"""

from __future__ import annotations

import csv
from pathlib import Path

from .aggregator import ReviewRecord


def load_reviews(path: str | Path) -> list[ReviewRecord]:
    records: list[ReviewRecord] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            text = (row.get("text") or "").strip()
            if not text:
                continue
            try:
                rating = int(float(row.get("rating") or 0))
            except ValueError:
                rating = 0
            rating = max(1, min(5, rating)) if rating else 3
            records.append(
                ReviewRecord(
                    product_id=(row.get("product_id") or "unknown").strip(),
                    product_name=(row.get("product_name") or "Unknown product").strip(),
                    rating=rating,
                    text=text,
                    date=(row.get("date") or "").strip(),
                )
            )
    return records
