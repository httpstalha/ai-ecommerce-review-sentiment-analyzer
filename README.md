# AI E-commerce Review Sentiment Analyzer

Small online sellers receive hundreds of customer reviews and cannot read
them all. The complaints that matter most — broken items, refund demands,
late deliveries — get buried, and by the time the seller notices, the
customer is gone and the listing's rating has dropped.

This project analyses product reviews offline (no API key, no model
download) and tells the seller, in seconds: **how customers feel, about
which aspect, and which reviews need a reply first.**

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Quick start](#quick-start)
- [API reference](#api-reference)
- [CLI](#cli)
- [Dashboard](#dashboard)
- [Evaluation](#evaluation)
- [Project structure](#project-structure)
- [Configuration](#configuration)
- [Tech stack](#tech-stack)
- [Author](#author)

## Features

| Feature | What it does |
| --- | --- |
| Sentiment analysis | Positive / neutral / negative with a score in [-1, 1] and confidence, handling negation ("not good"), intensifiers ("very bad") and phrases ("waste of money") |
| Aspect extraction | Detects which aspect a review talks about — quality, price, delivery, packaging, customer service, usability — and scores sentiment per aspect |
| Urgent-review alerts | Flags negative reviews mentioning broken/defective items, refunds, scams or delivery failures, ranked worst-first so the seller replies in the right order |
| Aggregation | Overall sentiment, per-product breakdown, rating distribution, per-aspect summary and a daily sentiment trend |
| FastAPI service | Analyse one review, a batch, or a whole CSV file over HTTP |
| Streamlit dashboard | Analyse a single review, explore the summary charts and triage urgent reviews |
| CLI | Same analysis from the terminal for scripts and cron jobs |
| Offline evaluation | Accuracy, precision, recall and F1 on a 40-review labeled set, plus a confusion matrix |

## How it works

```
Review text
   │
   ▼
┌──────────────┐   phrases ("waste of money") → scored first
│   Analyzer   │   words ("excellent", "broken") → scored with
│  (lexicon)   │   negation + intensifier handling
└──────┬───────┘
       │
       ├─► sentiment label + score + confidence
       ├─► aspects: quality / price / delivery / ...
       └─► urgency: negative + "broken"/"refund"/"scam" → alert
```

The lexicon is hand-built for e-commerce review language. Because it is
rule-based, it runs anywhere Python runs, needs no GPU, no paid API and no
internet — a real constraint for a small seller in Pakistan running this on
a laptop or a $5 VPS.

## Quick start

```bash
git clone https://github.com/httpstalha/ai-ecommerce-review-sentiment-analyzer.git
cd ai-ecommerce-review-sentiment-analyzer
pip install -r requirements.txt

# Analyse one review
python -m src.cli analyze "Absolutely amazing quality, but delivery was very late."

# Summarise the sample reviews (30 reviews, 3 products)
python -m src.cli summary data/sample_reviews.csv

# List the urgent reviews first
python -m src.cli alerts data/sample_reviews.csv

# Start the API
uvicorn src.api:app --reload

# Start the dashboard (in another terminal)
streamlit run app.py
```

Or with Docker:

```bash
docker compose up
# API at http://localhost:8000/docs, dashboard at http://localhost:8501
```

## API reference

| Endpoint | Method | Description |
| --- | --- | --- |
| `/health` | GET | Service status |
| `/analyze` | POST | Analyse one review; returns label, score, confidence and aspects |
| `/analyze/batch` | POST | Analyse a list of reviews; returns results, summary and alerts |
| `/summary` | POST | Summarise a CSV file from `data/` |
| `/alerts` | POST | Urgent reviews in a CSV file from `data/` |
| `/sample` | GET | Full summary + alerts for the bundled sample data |

Example request:

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"text": "The quality is terrible and delivery was late."}'
```

Example response:

```json
{
  "text": "The quality is terrible and delivery was late.",
  "score": -0.85,
  "label": "negative",
  "confidence": 0.82,
  "positive_words": [],
  "negative_words": ["terrible", "late"],
  "aspects": [
    {"aspect": "quality", "mentions": 1, "avg_score": -0.9, "label": "negative"},
    {"aspect": "delivery", "mentions": 1, "avg_score": -0.7, "label": "negative"}
  ]
}
```

## CLI

```bash
python -m src.cli analyze "Your review text here"
python -m src.cli aspects "Delivery was late but the quality is great"
python -m src.cli summary data/sample_reviews.csv
python -m src.cli alerts data/sample_reviews.csv --min-urgency 0.7
```

## Dashboard

The Streamlit dashboard has three tabs:

1. **Analyse a review** — paste a review, get its sentiment, score and per-aspect breakdown.
2. **Dashboard** — totals, average rating and sentiment, sentiment breakdown, worst aspects first, products ranked by negative share, and the daily sentiment trend.
3. **Urgent reviews** — the reviews that need a reply first, with the reason each one was flagged.

## Evaluation

`eval/run_eval.py` scores the analyzer on 40 hand-labeled reviews
(`data/labeled_eval.csv`) and writes `eval/results.json` with accuracy,
per-class precision/recall/F1, macro-F1 and the confusion matrix.

```bash
python eval/run_eval.py
```

| Metric | Result |
| --- | --- |
| Reviews evaluated | 40 |
| Accuracy | 100% |
| Macro-F1 | 1.00 |

(Numbers are from the latest local run on the project's own 40-review
labeled set; re-run the script to reproduce. A lexicon tuned for
e-commerce language scores perfectly on this small in-house set — treat
it as a regression check, not a claim about arbitrary review text.)

## Project structure

```text
ai-ecommerce-review-sentiment-analyzer/
├── app.py                  # Streamlit dashboard
├── src/
│   ├── api.py              # FastAPI service
│   ├── cli.py              # Command-line interface
│   └── sentiment/
│       ├── analyzer.py     # Lexicon sentiment analysis
│       ├── lexicon.py      # Sentiment words, phrases, negations
│       ├── aspects.py      # Aspect extraction + per-aspect sentiment
│       ├── aggregator.py   # Summary: products, aspects, trends
│       ├── alerts.py       # Urgent-review detection
│       └── data.py         # CSV loading
├── data/
│   ├── sample_reviews.csv  # 30 reviews across 3 products
│   └── labeled_eval.csv    # 40 labeled reviews for evaluation
├── eval/run_eval.py        # Offline evaluation script
├── tests/                  # 30+ tests (analyzer, aspects, aggregator, alerts, API)
├── Dockerfile
├── docker-compose.yml
└── .github/workflows/ci.yml
```

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `REVIEWS_DATA_DIR` | `data` | Directory the API/CLI read CSV files from |
| `API_HOST` | `0.0.0.0` | API bind host |
| `API_PORT` | `8000` | API port |

Copy `.env.example` to `.env` and adjust. No secrets are needed — the
analyzer is fully offline.

## Tech stack

- **Python 3.12** — FastAPI, Pydantic, Streamlit, pandas
- **Lexicon-based NLP** — dependency-free, offline sentiment analysis
- **pytest** — test suite
- **Docker / Docker Compose** — one-command deployment

## Author

**Muhammad Talha Mazhar** — [github.com/httpstalha](https://github.com/httpstalha)
