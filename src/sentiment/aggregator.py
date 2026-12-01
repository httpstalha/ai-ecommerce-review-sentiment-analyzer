"""Aggregation: turn a pile of analysed reviews into the numbers a seller
actually checks every morning — overall sentiment, per-product breakdown,
per-aspect breakdown, rating distribution and trend over time.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field

from .analyzer import SentimentResult, analyze
from .aspects import AspectSentiment, summarize_aspects


@dataclass
class ReviewRecord:
    product_id: str
    product_name: str
    rating: int  # 1..5 stars, as given by the customer
    text: str
    date: str = ""  # YYYY-MM-DD, optional

    def to_dict(self) -> dict:
        return {
            "product_id": self.product_id,
            "product_name": self.product_name,
            "rating": self.rating,
            "text": self.text,
            "date": self.date,
        }


@dataclass
class ProductSummary:
    product_id: str
    product_name: str
    review_count: int
    avg_rating: float
    avg_sentiment: float
    positive: int
    neutral: int
    negative: int
    negative_share: float

    def to_dict(self) -> dict:
        return {
            "product_id": self.product_id,
            "product_name": self.product_name,
            "review_count": self.review_count,
            "avg_rating": round(self.avg_rating, 2),
            "avg_sentiment": round(self.avg_sentiment, 3),
            "positive": self.positive,
            "neutral": self.neutral,
            "negative": self.negative,
            "negative_share": round(self.negative_share, 3),
        }


@dataclass
class Summary:
    total_reviews: int
    avg_rating: float
    avg_sentiment: float
    label_counts: dict[str, int]
    rating_distribution: dict[int, int]
    products: list[ProductSummary] = field(default_factory=list)
    aspects: list[AspectSentiment] = field(default_factory=list)
    daily_trend: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "total_reviews": self.total_reviews,
            "avg_rating": round(self.avg_rating, 2),
            "avg_sentiment": round(self.avg_sentiment, 3),
            "label_counts": self.label_counts,
            "rating_distribution": {str(k): v for k, v in self.rating_distribution.items()},
            "products": [p.to_dict() for p in self.products],
            "aspects": [a.to_dict() for a in self.aspects],
            "daily_trend": self.daily_trend,
        }


def summarize(records: list[ReviewRecord]) -> Summary:
    """Aggregate analysed reviews into a dashboard-ready summary."""
    if not records:
        return Summary(
            total_reviews=0,
            avg_rating=0.0,
            avg_sentiment=0.0,
            label_counts={"positive": 0, "neutral": 0, "negative": 0},
            rating_distribution={},
        )

    results: list[SentimentResult] = [analyze(r.text) for r in records]
    label_counts = Counter(r.label for r in results)
    rating_dist = Counter(r.rating for r in records)

    by_product: dict[str, list[tuple[ReviewRecord, SentimentResult]]] = defaultdict(list)
    for record, result in zip(records, results):
        by_product[record.product_id].append((record, result))

    products: list[ProductSummary] = []
    for product_id, pairs in by_product.items():
        counts = Counter(result.label for _, result in pairs)
        total = len(pairs)
        products.append(
            ProductSummary(
                product_id=product_id,
                product_name=pairs[0][0].product_name,
                review_count=total,
                avg_rating=sum(r.rating for r, _ in pairs) / total,
                avg_sentiment=sum(res.score for _, res in pairs) / total,
                positive=counts.get("positive", 0),
                neutral=counts.get("neutral", 0),
                negative=counts.get("negative", 0),
                negative_share=counts.get("negative", 0) / total,
            )
        )
    products.sort(key=lambda p: p.negative_share, reverse=True)

    daily: dict[str, list[float]] = defaultdict(list)
    for record, result in zip(records, results):
        if record.date:
            daily[record.date].append(result.score)
    daily_trend = [
        {
            "date": date,
            "reviews": len(scores),
            "avg_sentiment": round(sum(scores) / len(scores), 3),
        }
        for date, scores in sorted(daily.items())
    ]

    return Summary(
        total_reviews=len(records),
        avg_rating=sum(r.rating for r in records) / len(records),
        avg_sentiment=sum(r.score for r in results) / len(results),
        label_counts={
            "positive": label_counts.get("positive", 0),
            "neutral": label_counts.get("neutral", 0),
            "negative": label_counts.get("negative", 0),
        },
        rating_distribution=dict(sorted(rating_dist.items())),
        products=products,
        aspects=summarize_aspects([r.text for r in records]),
        daily_trend=daily_trend,
    )
