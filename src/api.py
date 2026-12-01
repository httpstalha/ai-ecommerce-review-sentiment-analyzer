"""FastAPI service: analyse reviews, summarise a batch, list urgent alerts."""

from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fastapi import FastAPI, HTTPException  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from sentiment import alerts as alerts_mod  # noqa: E402
from sentiment import analyze, analyze_batch, aspect_sentiments, find_alerts, load_reviews, summarize  # noqa: E402
from sentiment.aggregator import ReviewRecord  # noqa: E402

app = FastAPI(
    title="Review Sentiment Analyzer",
    description=(
        "Lexicon-based sentiment analysis, aspect extraction and urgent-review "
        "alerts for small e-commerce sellers."
    ),
    version="0.1.0",
)

DATA_DIR = Path(os.environ.get("REVIEWS_DATA_DIR", "data"))


class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Review text to analyse")


class BatchRequest(BaseModel):
    reviews: list[ReviewRecord] = Field(..., min_length=1)


class FileRequest(BaseModel):
    filename: str = Field("sample_reviews.csv", description="CSV file inside the data directory")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "review-sentiment-analyzer"}


@app.post("/analyze")
def analyze_one(payload: AnalyzeRequest) -> dict:
    result = analyze(payload.text)
    return {
        **result.to_dict(),
        "aspects": [a.to_dict() for a in aspect_sentiments(payload.text)],
    }


@app.post("/analyze/batch")
def analyze_many(payload: BatchRequest) -> dict:
    results = analyze_batch([r.text for r in payload.reviews])
    return {
        "count": len(results),
        "results": [r.to_dict() for r in results],
        "summary": summarize(payload.reviews).to_dict(),
        "alerts": [a.to_dict() for a in find_alerts(payload.reviews)],
    }


@app.post("/summary")
def summary_from_file(payload: FileRequest) -> dict:
    path = DATA_DIR / payload.filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail=f"file not found: {payload.filename}")
    return summarize(load_reviews(path)).to_dict()


@app.post("/alerts")
def alerts_from_file(payload: FileRequest) -> dict:
    path = DATA_DIR / payload.filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail=f"file not found: {payload.filename}")
    found = find_alerts(load_reviews(path))
    return {"count": len(found), "alerts": [a.to_dict() for a in found]}


@app.get("/sample")
def sample() -> dict:
    """Analyse the bundled sample reviews and return the full summary."""
    path = DATA_DIR / "sample_reviews.csv"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="sample_reviews.csv not found")
    records = load_reviews(path)
    return {
        "summary": summarize(records).to_dict(),
        "alerts": [a.to_dict() for a in find_alerts(records)],
    }
