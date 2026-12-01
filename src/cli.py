"""Command-line interface.

Usage:
    python -m src.cli analyze "This product is amazing!"
    python -m src.cli summary data/sample_reviews.csv
    python -m src.cli alerts data/sample_reviews.csv
    python -m src.cli aspects "Delivery was late but the quality is great"
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sentiment import analyze, aspect_sentiments, find_alerts, load_reviews, summarize  # noqa: E402


def _cmd_analyze(args: argparse.Namespace) -> int:
    result = analyze(args.text)
    print(json.dumps({**result.to_dict(), "aspects": [a.to_dict() for a in aspect_sentiments(args.text)]}, indent=2))
    return 0


def _cmd_aspects(args: argparse.Namespace) -> int:
    print(json.dumps([a.to_dict() for a in aspect_sentiments(args.text)], indent=2))
    return 0


def _cmd_summary(args: argparse.Namespace) -> int:
    records = load_reviews(args.file)
    print(json.dumps(summarize(records).to_dict(), indent=2))
    return 0


def _cmd_alerts(args: argparse.Namespace) -> int:
    records = load_reviews(args.file)
    found = find_alerts(records, min_urgency=args.min_urgency)
    print(json.dumps({"count": len(found), "alerts": [a.to_dict() for a in found]}, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="review-sentiment", description="Analyse e-commerce product reviews")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("analyze", help="Analyse one review")
    p.add_argument("text")
    p.set_defaults(func=_cmd_analyze)

    p = sub.add_parser("aspects", help="Aspect sentiment for one review")
    p.add_argument("text")
    p.set_defaults(func=_cmd_aspects)

    p = sub.add_parser("summary", help="Summarise a CSV of reviews")
    p.add_argument("file")
    p.set_defaults(func=_cmd_summary)

    p = sub.add_parser("alerts", help="List urgent reviews in a CSV")
    p.add_argument("file")
    p.add_argument("--min-urgency", type=float, default=0.5)
    p.set_defaults(func=_cmd_alerts)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
