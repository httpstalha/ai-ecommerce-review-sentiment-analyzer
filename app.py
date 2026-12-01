"""Streamlit dashboard for the review sentiment analyzer."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve() / "src"))

import pandas as pd
import streamlit as st

from sentiment import analyze, aspect_sentiments, find_alerts, load_reviews, summarize

DATA_DIR = Path(os.environ.get("REVIEWS_DATA_DIR", "data"))

st.set_page_config(page_title="Review Sentiment Analyzer", layout="wide")
st.title("📋 Review Sentiment Analyzer")
st.caption("See what customers really think — sentiment, aspects and urgent reviews, in one place.")

tab_analyze, tab_dashboard, tab_alerts = st.tabs(["Analyse a review", "Dashboard", "Urgent reviews"])

with tab_analyze:
    text = st.text_area("Paste a customer review", height=120, placeholder="The quality is amazing but delivery was very late...")
    if st.button("Analyse", type="primary") and text.strip():
        result = analyze(text)
        col1, col2, col3 = st.columns(3)
        col1.metric("Sentiment", result.label.capitalize())
        col2.metric("Score", f"{result.score:+.2f}")
        col3.metric("Confidence", f"{result.confidence:.0%}")
        st.write("**Aspects mentioned**")
        aspects = aspect_sentiments(text)
        if aspects:
            st.dataframe(
                pd.DataFrame([a.to_dict() for a in aspects]),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No product aspect detected in this review.")
        if result.positive_words:
            st.write("Positive signals:", ", ".join(result.positive_words))
        if result.negative_words:
            st.write("Negative signals:", ", ".join(result.negative_words))

with tab_dashboard:
    files = sorted(p.name for p in DATA_DIR.glob("*.csv"))
    chosen = st.selectbox("Review file", files, index=files.index("sample_reviews.csv") if "sample_reviews.csv" in files else 0)
    records = load_reviews(DATA_DIR / chosen)
    summary = summarize(records)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Reviews", summary.total_reviews)
    col2.metric("Avg rating", f"{summary.avg_rating:.2f} ★")
    col3.metric("Avg sentiment", f"{summary.avg_sentiment:+.2f}")
    col4.metric("Negative", summary.label_counts["negative"])

    st.subheader("Sentiment breakdown")
    st.bar_chart(pd.Series(summary.label_counts))

    st.subheader("Aspect sentiment (worst first)")
    if summary.aspects:
        st.dataframe(pd.DataFrame([a.to_dict() for a in summary.aspects]), use_container_width=True, hide_index=True)

    st.subheader("Products by negative share")
    if summary.products:
        st.dataframe(pd.DataFrame([p.to_dict() for p in summary.products]), use_container_width=True, hide_index=True)

    if summary.daily_trend:
        st.subheader("Sentiment trend")
        st.line_chart(pd.DataFrame(summary.daily_trend).set_index("date")["avg_sentiment"])

with tab_alerts:
    files = sorted(p.name for p in DATA_DIR.glob("*.csv"))
    chosen = st.selectbox("Review file ", files, index=files.index("sample_reviews.csv") if "sample_reviews.csv" in files else 0, key="alerts-file")
    found = find_alerts(load_reviews(DATA_DIR / chosen))
    st.write(f"**{len(found)} urgent reviews** need a reply first.")
    for alert in found:
        with st.expander(f"🔴 {alert.product_name} — {alert.rating}★ (urgency {alert.urgency:.2f})"):
            st.write(alert.text)
            st.write("Why flagged:", "; ".join(alert.reasons))
