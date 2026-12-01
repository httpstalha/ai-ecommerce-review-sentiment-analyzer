from sentiment import analyze, analyze_batch


def test_clearly_positive():
    r = analyze("Absolutely amazing product, I love it!")
    assert r.label == "positive"
    assert r.score > 0.5
    assert r.confidence > 0


def test_clearly_negative():
    r = analyze("Terrible product, completely broken on arrival.")
    assert r.label == "negative"
    assert r.score < -0.5


def test_neutral_statement():
    r = analyze("The product is okay, nothing special.")
    assert r.label == "neutral"


def test_empty_text_is_neutral():
    r = analyze("")
    assert r.label == "neutral"
    assert r.score == 0.0


def test_negation_flips_polarity():
    assert analyze("The product is not good at all.").label == "negative"
    assert analyze("This is not bad, actually quite nice.").label in {"positive", "neutral"}


def test_intensifier_strengthens():
    mild = analyze("The product is bad.")
    strong = analyze("The product is extremely bad.")
    assert strong.score < mild.score


def test_phrase_waste_of_money():
    r = analyze("Very disappointing, waste of money.")
    assert r.label == "negative"
    assert "waste of money" in r.negative_words


def test_mixed_review_is_neutral_or_mild():
    r = analyze("Great sound but the battery life is poor.")
    assert r.label in {"neutral", "positive", "negative"}
    assert abs(r.score) < 0.6


def test_score_is_bounded():
    for text in [
        "excellent amazing wonderful perfect love best great fantastic",
        "terrible awful horrible worst hate useless broken scam",
    ]:
        r = analyze(text)
        assert -1.0 <= r.score <= 1.0
        assert 0.0 <= r.confidence <= 1.0


def test_batch_returns_one_result_per_text():
    results = analyze_batch(["I love it!", "Terrible.", "It is okay."])
    assert [r.label for r in results] == ["positive", "negative", "neutral"]


def test_positive_words_recorded():
    r = analyze("Excellent quality and great value.")
    assert "excellent" in r.positive_words
    assert "great" in r.positive_words


def test_to_dict_round_trip():
    r = analyze("Love it!")
    d = r.to_dict()
    assert d["label"] == "positive"
    assert d["text"] == "Love it!"
    assert set(d) == {"text", "score", "label", "confidence", "positive_words", "negative_words"}
