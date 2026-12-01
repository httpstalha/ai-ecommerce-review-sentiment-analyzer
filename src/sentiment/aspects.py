"""Aspect extraction: which product aspect is a review talking about,
and how does the reviewer feel about that aspect?

Aspects are the things sellers can actually act on — quality, price,
delivery, packaging, customer service and usability — so each review is
scanned for aspect keywords and the sentiment near each keyword is scored
with the same lexicon the main analyser uses.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import lexicon
from .analyzer import analyze

# aspect -> keywords that signal the review is about this aspect
ASPECT_KEYWORDS: dict[str, list[str]] = {
    "quality": [
        "quality", "material", "fabric", "sturdy", "durable", "build",
        "craftsmanship", "finish", "texture", "made", "feel", "looks",
        "design", "colour", "color", "size", "fit", "seam", "stitching",
    ],
    "price": [
        "price", "cost", "expensive", "cheap", "affordable", "overpriced",
        "worth", "value", "money", "budget", "discount", "deal", "sale",
    ],
    "delivery": [
        "delivery", "shipping", "arrived", "arrive", "delivered", "package",
        "courier", "tracking", "late", "fast delivery", "on time", "delay",
        "dispatch", "shipment",
    ],
    "packaging": [
        "packaging", "pack", "packed", "box", "wrap", "wrapping", "sealed",
        "bubble", "protection",
    ],
    "customer_service": [
        "customer service", "support", "seller", "response", "refund",
        "return", "exchange", "helpful", "rude", "communication", "contact",
    ],
    "usability": [
        "easy", "use", "using", "works", "working", "setup", "install",
        "instructions", "manual", "battery", "performance", "speed",
        "features", "function",
    ],
}

ASPECTS = list(ASPECT_KEYWORDS)


@dataclass
class AspectSentiment:
    aspect: str
    mentions: int
    avg_score: float
    label: str

    def to_dict(self) -> dict:
        return {
            "aspect": self.aspect,
            "mentions": self.mentions,
            "avg_score": round(self.avg_score, 3),
            "label": self.label,
        }


def _aspect_mentioned(text_lower: str, keywords: list[str]) -> bool:
    return any(kw in text_lower for kw in keywords)


def _label_for(score: float) -> str:
    if score >= 0.15:
        return "positive"
    if score <= -0.15:
        return "negative"
    return "neutral"


def extract_aspects(text: str) -> list[str]:
    """Return the aspects mentioned in a review, in canonical order."""
    lowered = text.lower()
    return [a for a in ASPECTS if _aspect_mentioned(lowered, ASPECT_KEYWORDS[a])]


def _sentence_scores(text: str) -> list[tuple[str, float]]:
    """Split into sentences and score each one."""
    sentences = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    return [(s, analyze(s).score) for s in sentences]


def aspect_sentiments(text: str) -> list[AspectSentiment]:
    """Per-aspect sentiment for one review.

    A sentence contributes to an aspect when it mentions that aspect's
    keywords; if a review has no sentence boundaries, the whole review
    score is used for every mentioned aspect.
    """
    lowered = text.lower()
    mentioned = extract_aspects(text)
    if not mentioned:
        return []

    sentence_scores = _sentence_scores(text)
    out: list[AspectSentiment] = []
    for aspect in mentioned:
        keywords = ASPECT_KEYWORDS[aspect]
        scores = [
            score
            for sentence, score in sentence_scores
            if _aspect_mentioned(sentence.lower(), keywords)
        ]
        if not scores:
            scores = [analyze(text).score]
        avg = sum(scores) / len(scores)
        out.append(
            AspectSentiment(
                aspect=aspect,
                mentions=len(scores),
                avg_score=round(avg, 3),
                label=_label_for(avg),
            )
        )
    return out


def summarize_aspects(texts: list[str]) -> list[AspectSentiment]:
    """Aggregate aspect sentiment across many reviews."""
    totals: dict[str, list[float]] = {a: [] for a in ASPECTS}
    for text in texts:
        for item in aspect_sentiments(text):
            totals[item.aspect].append(item.avg_score)
    out = []
    for aspect in ASPECTS:
        scores = totals[aspect]
        if not scores:
            continue
        avg = sum(scores) / len(scores)
        out.append(
            AspectSentiment(
                aspect=aspect,
                mentions=len(scores),
                avg_score=round(avg, 3),
                label=_label_for(avg),
            )
        )
    out.sort(key=lambda a: a.avg_score)
    return out
