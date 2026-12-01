"""Lexicon-based sentiment analysis for product reviews.

The analyzer is deliberately dependency-free: it runs offline with no API
key and no model download, which is what a small seller needs. It combines
the lexicon in ``lexicon.py`` with negation handling ("not good"),
intensifiers ("very bad"), multi-word phrases ("waste of money") and
exclamation emphasis.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import lexicon

_TOKEN_RE = re.compile(r"[a-z]+(?:'[a-z]+)?")
_WORD_RE = re.compile(r"[a-z']+")

POSITIVE_THRESHOLD = 0.15
NEGATIVE_THRESHOLD = -0.15


@dataclass
class SentimentResult:
    """Result of analysing one review."""

    text: str
    score: float  # compound score in [-1, 1]
    label: str  # "positive" | "neutral" | "negative"
    confidence: float  # 0..1, how far the score sits from the neutral band
    positive_words: list[str] = field(default_factory=list)
    negative_words: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "score": round(self.score, 3),
            "label": self.label,
            "confidence": round(self.confidence, 3),
            "positive_words": self.positive_words,
            "negative_words": self.negative_words,
        }


def _label_for(score: float) -> str:
    if score >= POSITIVE_THRESHOLD:
        return "positive"
    if score <= NEGATIVE_THRESHOLD:
        return "negative"
    return "neutral"


def _confidence_for(score: float) -> float:
    """Distance from the neutral band, normalised to 0..1."""
    if score >= POSITIVE_THRESHOLD:
        return min(1.0, (score - POSITIVE_THRESHOLD) / (1.0 - POSITIVE_THRESHOLD))
    if score <= NEGATIVE_THRESHOLD:
        return min(1.0, (abs(score) - abs(NEGATIVE_THRESHOLD)) / (1.0 - abs(NEGATIVE_THRESHOLD)))
    return 0.0


def analyze(text: str) -> SentimentResult:
    """Analyse one review and return its sentiment."""
    if not text or not text.strip():
        return SentimentResult(text=text or "", score=0.0, label="neutral", confidence=0.0)

    lowered = text.lower()
    tokens = _TOKEN_RE.findall(lowered)

    total = 0.0
    weight = 0.0
    positive_words: list[str] = []
    negative_words: list[str] = []

    # 1. Multi-word phrases first; remove matched text so words are not
    #    double-counted.
    remaining = lowered
    for phrase, phrase_score in lexicon.PHRASES.items():
        if phrase in remaining:
            total += phrase_score
            weight += abs(phrase_score)
            if phrase_score > 0:
                positive_words.append(phrase)
            else:
                negative_words.append(phrase)
            remaining = remaining.replace(phrase, " ", 1)

    remaining_tokens = _TOKEN_RE.findall(remaining)

    # 2. Single words, with a 3-token look-back for negations/intensifiers.
    for i, token in enumerate(remaining_tokens):
        base = lexicon.POSITIVE_WORDS.get(token)
        if base is None:
            base = lexicon.NEGATIVE_WORDS.get(token)
        if base is None:
            continue

        window = remaining_tokens[max(0, i - 3) : i]
        multiplier = 1.0
        negated = False
        for prev in window:
            if prev in lexicon.NEGATIONS:
                negated = True
            if prev in lexicon.INTENSIFIERS:
                multiplier *= lexicon.INTENSIFIERS[prev]

        value = base * multiplier
        if negated:
            # A negated sentiment is real but milder: "not great" is
            # negative, "not bad" is only mildly positive.
            value = -value * 0.6

        total += value
        weight += abs(value)
        if value > 0:
            positive_words.append(token)
        elif value < 0:
            negative_words.append(token)

    # 3. Normalise: average of the matched signals, dampened so a single
    #    strong word does not saturate the score.
    if weight == 0:
        score = 0.0
    else:
        raw = total / max(1, len(positive_words) + len(negative_words))
        score = max(-1.0, min(1.0, raw))

    # 4. Exclamation marks amplify the dominant direction slightly.
    if "!" in text and score != 0:
        score = max(-1.0, min(1.0, score * 1.15))

    score = round(score, 3)
    return SentimentResult(
        text=text,
        score=score,
        label=_label_for(score),
        confidence=round(_confidence_for(score), 3),
        positive_words=positive_words,
        negative_words=negative_words,
    )


def analyze_batch(texts: list[str]) -> list[SentimentResult]:
    """Analyse many reviews at once."""
    return [analyze(t) for t in texts]
