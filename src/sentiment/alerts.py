"""Urgent-review alerts: flag the reviews a seller must answer first.

A review is urgent when it is negative AND signals a problem that can
cost repeat sales — a broken or defective item, a refund demand, a
delivery failure, or a warning to other buyers. Urgency is scored so the
seller's inbox can be sorted worst-first.
"""

from __future__ import annotations

from dataclasses import dataclass

from .aggregator import ReviewRecord
from .analyzer import SentimentResult, analyze

# keyword -> urgency weight; a review matching several of these is worse
URGENCY_KEYWORDS: dict[str, float] = {
    "broken": 1.0,
    "defective": 1.0,
    "damaged": 0.9,
    "scam": 1.0,
    "fake": 0.9,
    "fraud": 1.0,
    "refund": 0.9,
    "never again": 0.8,
    "do not buy": 0.9,
    "dont buy": 0.9,
    "don't buy": 0.9,
    "waste of money": 0.9,
    "stopped working": 0.9,
    "does not work": 0.9,
    "doesnt work": 0.9,
    "doesn't work": 0.9,
    "missing": 0.7,
    "wrong item": 0.8,
    "wrong product": 0.8,
    "never arrived": 0.9,
    "not delivered": 0.8,
    "cracked": 0.8,
    "injured": 0.8,
    "unsafe": 1.0,
    "allergic": 0.9,
    "chargeback": 1.0,
    "legal": 0.8,
    "report": 0.6,
    "complaint": 0.6,
}


@dataclass
class Alert:
    product_id: str
    product_name: str
    text: str
    rating: int
    sentiment_score: float
    urgency: float  # 0..1
    reasons: list[str]

    def to_dict(self) -> dict:
        return {
            "product_id": self.product_id,
            "product_name": self.product_name,
            "text": self.text,
            "rating": self.rating,
            "sentiment_score": round(self.sentiment_score, 3),
            "urgency": round(self.urgency, 3),
            "reasons": self.reasons,
        }


def urgency_for(text: str, result: SentimentResult, rating: int) -> tuple[float, list[str]]:
    """Score urgency in [0, 1] and list the reasons it fired."""
    lowered = text.lower()
    reasons: list[str] = []
    urgency = 0.0

    if result.label == "negative":
        urgency += 0.35
        reasons.append(f"negative sentiment ({result.score})")
    elif result.label == "neutral" and rating <= 2:
        urgency += 0.2
        reasons.append(f"low rating ({rating} stars)")

    if rating <= 2:
        urgency += 0.25
        reasons.append(f"low rating ({rating} stars)")
    elif rating == 1:
        urgency += 0.1

    for keyword, weight in URGENCY_KEYWORDS.items():
        if keyword in lowered:
            urgency += weight * 0.35
            reasons.append(f"mentions '{keyword}'")

    return min(1.0, round(urgency, 3)), reasons


def find_alerts(records: list[ReviewRecord], min_urgency: float = 0.5) -> list[Alert]:
    """Return urgent reviews, sorted worst-first."""
    alerts: list[Alert] = []
    for record in records:
        result = analyze(record.text)
        urgency, reasons = urgency_for(record.text, result, record.rating)
        if urgency >= min_urgency:
            alerts.append(
                Alert(
                    product_id=record.product_id,
                    product_name=record.product_name,
                    text=record.text,
                    rating=record.rating,
                    sentiment_score=result.score,
                    urgency=urgency,
                    reasons=reasons,
                )
            )
    alerts.sort(key=lambda a: a.urgency, reverse=True)
    return alerts
