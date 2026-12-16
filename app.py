"""Market Mapper web app. Run locally with:  streamlit run app.py"""
import io
import os
import tempfile

import pandas as pd
import streamlit as st

from analysis import build_map, build_workbook, in_market, metrics
from finder import find
from markets import MARKETS, UTAH_COUNTY_AREAS, UTAH_COUNTY_BOUNDS

st.set_page_config(page_title="Market Mapper", layout="wide")
st.title("Market Mapper")
st.caption("Map every competitor in a local market: who they are, how big they are, and how concentrated the market is.")


def get_key():
    try:
        if "GOOGLE_PLACES_API_KEY" in st.secrets:
            return st.secrets["GOOGLE_PLACES_API_KEY"]
    except Exception:
        pass
    return os.environ.get("GOOGLE_PLACES_API_KEY")


key = get_key()
SAMPLE_DIR = os.path.join(os.path.dirname(__file__), "samples")
samples = sorted(f for f in os.listdir(SAMPLE_DIR) if f.endswith("-raw.csv")) if os.path.isdir(SAMPLE_DIR) else []

mode = st.radio("Data", ["View a saved market", "Run a new search"], horizontal=True,
                index=0 if samples else 1)

df, market_name = None, None
if mode == "View a saved market":
    if not samples:
        st.info("No saved markets yet.")
    else:
        pick = st.selectbox("Market", samples, format_func=lambda f: f.replace("-raw.csv", "").replace("-", " ").title())
        df = pd.read_csv(os.path.join(SAMPLE_DIR, pick), keep_default_na=False,
                         dtype={"drop_reason": str, "in_market": str})
        df["review_count"] = pd.to_numeric(df["review_count"], errors="coerce").fillna(0).astype(int)
        df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
        df["lng"] = pd.to_numeric(df["lng"], errors="coerce")
        market_name = pick.replace("-raw.csv", "").replace("-", " ").title()
else:
    preset = st.selectbox("Start from", list(MARKETS) + ["Custom"])
    base = MARKETS.get(preset, {"terms": [], "areas": UTAH_COUNTY_AREAS, "bounds": UTAH_COUNTY_BOUNDS,
                                "include_types": [], "include_words": [], "exclude_words": [], "brands": []})
    c1, c2 = st.columns(2)
    terms = c1.text_area("Search terms (one per line)", "\n".join(base["terms"]), height=150)
    areas = c2.text_area("Cities (one per line)", "\n".join(base["areas"]), height=150)
    words = st.text_input("Name keywords that mean a place belongs in the market (comma separated)",
                          ", ".join(base["include_words"]))
    market = {**base,
              "terms": [t.strip() for t in terms.splitlines() if t.strip()],
              "areas": [a.strip() for a in areas.splitlines() if a.strip()],
              "include_words": [w.strip().lower() for w in words.split(",") if w.strip()]}
    n_q = len(market["terms"]) * len(market["areas"])
    if preset == "Custom":
        st.caption("Custom searches keep only places whose names match your keywords, inside Utah County.")
    st.caption(f"{n_q} searches. Each takes a few seconds.")
    if not key:
        st.warning("This copy of the app has no Google Places API key, so new searches are turned off.")
    elif n_q > 60:
        st.warning("Please keep it to 60 searches or fewer.")
    elif st.button("Run search", type="primary"):
        log = st.empty()
        lines = []

        def say(msg):
            lines.append(msg)
            log.code("\n".join(lines[-8:]))

        with st.spinner("Searching Google Maps..."):
            st.session_state["df"] = find(key, market, log=say)
            st.session_state["name"] = preset if preset != "Custom" else ", ".join(market["terms"][:2])
    df = st.session_state.get("df")
    market_name = st.session_state.get("name")

if df is not None and not df.empty:
    m = metrics(df)
    st.subheader(market_name)
    a, b, c, d = st.columns(4)
    a.metric("Stores in market", m["stores"])
    b.metric("Distinct brands", m["brands"])
    c.metric("Top 4 brands' share", f"{m['cr4']:.0%}")
    read = "Fragmented" if m["hhi"] < 1000 else "Moderately concentrated" if m["hhi"] <= 1800 else "Highly concentrated"
    d.metric("HHI", f"{m['hhi']:,.0f}", read, delta_color="off")
    st.caption("Shares use each brand's share of Google reviews as a stand-in for revenue share.")

    left, right = st.columns([1, 1])
    with left:
        st.markdown("**Largest brands by review share**")
        top = pd.DataFrame(m["top"], columns=["Brand", "Share"]).set_index("Brand")
        st.bar_chart(top, horizontal=True)
    with right:
        st.markdown("**Where they are**")
        pts = in_market(df).dropna(subset=["lat", "lng"]).rename(columns={"lng": "lon"})
        st.map(pts[["lat", "lon"]])

    st.markdown("**Stores**")
    show = in_market(df)[["name", "brand", "address", "review_count", "rating", "website"]]
    st.dataframe(show, width="stretch", hide_index=True)
    with st.expander("Places the filter wasn't sure about, or excluded"):
        st.dataframe(df[df["in_market"] != "Y"][["name", "address", "review_count", "primary_type", "in_market", "drop_reason"]],
                     width="stretch", hide_index=True)

    with tempfile.TemporaryDirectory() as tmp:
        x = os.path.join(tmp, "map.xlsx")
        h = os.path.join(tmp, "map.html")
        build_workbook(df, market_name, x)
        build_map(df, market_name, h)
        c1, c2, c3 = st.columns(3)
        c1.download_button("Download Excel market map", open(x, "rb").read(), "market-map.xlsx")
        c2.download_button("Download interactive map", open(h, "rb").read(), "market-map.html")
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        c3.download_button("Download raw data", buf.getvalue(), "market-raw.csv")
