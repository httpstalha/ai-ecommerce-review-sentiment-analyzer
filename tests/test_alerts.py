from sentiment.aggregator import ReviewRecord
from sentiment.alerts import find_alerts, urgency_for
from sentiment.analyzer import analyze


def test_broken_refund_review_is_urgent():
    record = ReviewRecord("P1", "Earbuds", 1, "Broken on arrival, I want a refund!", "2026-11-23")
    urgency, reasons = urgency_for(record.text, analyze(record.text), record.rating)
    assert urgency >= 0.5
    assert any("broken" in r or "refund" in r for r in reasons)


def test_happy_review_is_not_urgent():
    record = ReviewRecord("P1", "Earbuds", 5, "Absolutely amazing, love it!", "2026-11-20")
    urgency, _ = urgency_for(record.text, analyze(record.text), record.rating)
    assert urgency < 0.5


def test_find_alerts_sorted_worst_first():
    records = [
        ReviewRecord("P1", "Earbuds", 2, "Late delivery, a bit slow.", "2026-11-21"),
        ReviewRecord("P1", "Earbuds", 1, "Scam! Fake product, broken. I want a refund!", "2026-11-22"),
        ReviewRecord("P1", "Earbuds", 5, "Great product, love it.", "2026-11-20"),
    ]
    alerts = find_alerts(records)
    assert len(alerts) == 2
    assert alerts[0].urgency >= alerts[1].urgency
    assert "Scam" in alerts[0].text


def test_high_min_urgency_filters_more():
    records = [
        ReviewRecord("P1", "Earbuds", 1, "Terrible, broken on arrival.", "2026-11-22"),
    ]
    assert len(find_alerts(records, min_urgency=0.5)) == 1
    assert len(find_alerts(records, min_urgency=0.99)) == 0
