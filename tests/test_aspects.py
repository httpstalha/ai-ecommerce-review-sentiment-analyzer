from sentiment.aspects import aspect_sentiments, extract_aspects, summarize_aspects


def test_extract_quality_and_delivery():
    aspects = extract_aspects("The quality is great but delivery was late.")
    assert "quality" in aspects
    assert "delivery" in aspects


def test_extract_no_aspect():
    assert extract_aspects("I love it!") == []


def test_aspect_sentiment_per_sentence():
    results = aspect_sentiments("The quality is excellent. Delivery was terrible.")
    by_aspect = {r.aspect: r for r in results}
    assert by_aspect["quality"].label == "positive"
    assert by_aspect["delivery"].label == "negative"


def test_summarize_aspects_sorts_worst_first():
    summary = summarize_aspects([
        "The quality is amazing and the price is great.",
        "Terrible quality, and delivery was awful.",
        "Delivery was late again, very slow shipping.",
    ])
    assert summary[0].aspect == "delivery"
    assert summary[0].avg_score < 0
    by_aspect = {a.aspect: a for a in summary}
    assert by_aspect["quality"].mentions == 2


def test_summarize_aspects_empty():
    assert summarize_aspects(["I love it!", "Great!"]) == []
