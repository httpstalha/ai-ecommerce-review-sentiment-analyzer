from fastapi.testclient import TestClient

from api import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_analyze_positive():
    r = client.post("/analyze", json={"text": "Absolutely amazing product, I love it!"})
    assert r.status_code == 200
    data = r.json()
    assert data["label"] == "positive"
    assert "aspects" in data


def test_analyze_negative_with_aspects():
    r = client.post("/analyze", json={"text": "The quality is terrible and delivery was late."})
    assert r.status_code == 200
    data = r.json()
    assert data["label"] == "negative"
    aspects = {a["aspect"] for a in data["aspects"]}
    assert {"quality", "delivery"} <= aspects


def test_analyze_empty_text_rejected():
    r = client.post("/analyze", json={"text": ""})
    assert r.status_code == 422


def test_batch_and_summary():
    payload = {
        "reviews": [
            {"product_id": "P1", "product_name": "Earbuds", "rating": 5, "text": "Love it!", "date": "2026-11-20"},
            {"product_id": "P1", "product_name": "Earbuds", "rating": 1, "text": "Terrible, broken. I want a refund!", "date": "2026-11-21"},
        ]
    }
    r = client.post("/analyze/batch", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["count"] == 2
    assert data["summary"]["total_reviews"] == 2
    assert len(data["alerts"]) == 1


def test_sample_endpoint():
    r = client.get("/sample")
    assert r.status_code == 200
    data = r.json()
    assert data["summary"]["total_reviews"] == 30
    assert data["summary"]["label_counts"]["negative"] >= 5
    assert len(data["alerts"]) >= 3


def test_summary_missing_file_404():
    r = client.post("/summary", json={"filename": "nope.csv"})
    assert r.status_code == 404
