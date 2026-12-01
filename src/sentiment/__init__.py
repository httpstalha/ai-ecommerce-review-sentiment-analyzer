"""Customer review sentiment analyzer for small e-commerce sellers."""

from .analyzer import SentimentResult, analyze, analyze_batch
from .aspects import AspectSentiment, aspect_sentiments, extract_aspects, summarize_aspects
from .aggregator import ProductSummary, ReviewRecord, Summary, summarize
from .alerts import Alert, find_alerts, urgency_for
from .data import load_reviews

__all__ = [
    "SentimentResult",
    "analyze",
    "analyze_batch",
    "AspectSentiment",
    "aspect_sentiments",
    "extract_aspects",
    "summarize_aspects",
    "ProductSummary",
    "ReviewRecord",
    "Summary",
    "summarize",
    "Alert",
    "find_alerts",
    "urgency_for",
    "load_reviews",
]
