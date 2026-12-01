from sentiment.aggregator import ReviewRecord, summarize


def _records():
    return [
        ReviewRecord("P1", "Earbuds", 5, "Absolutely amazing, love it!", "2026-11-20"),
        ReviewRecord("P1", "Earbuds", 1, "Terrible, broken on arrival. Do not buy!", "2026-11-21"),
        ReviewRecord("P2", "T-Shirt", 4, "Good quality, nice fit.", "2026-11-20"),
        ReviewRecord("P2", "T-Shirt", 2, "Poor quality and overpriced.", "2026-11-21"),
    ]


def test_summary_counts():
    s = summarize(_records())
    assert s.total_reviews == 4
    assert s.label_counts["positive"] == 2
    assert s.label_counts["negative"] == 2
    assert s.rating_distribution == {1: 1, 2: 1, 4: 1, 5: 1}


def test_summary_avg_rating():
    s = summarize(_records())
    assert s.avg_rating == 3.0


def test_products_sorted_by_negative_share():
    s = summarize(_records())
    assert len(s.products) == 2
    assert all(p.negative_share == 0.5 for p in s.products)
    assert {p.product_id for p in s.products} == {"P1", "P2"}


def test_daily_trend():
    s = summarize(_records())
    assert [d["date"] for d in s.daily_trend] == ["2026-11-20", "2026-11-21"]
    assert s.daily_trend[0]["reviews"] == 2


def test_empty_summary():
    s = summarize([])
    assert s.total_reviews == 0
    assert s.avg_rating == 0.0
    assert s.products == []


def test_summary_to_dict_is_jsonable():
    import json

    s = summarize(_records())
    parsed = json.loads(json.dumps(s.to_dict()))
    assert parsed["total_reviews"] == 4
    assert parsed["aspects"]
