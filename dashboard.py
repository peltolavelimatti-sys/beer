import streamlit as st
import pandas as pd
import plotly.express as px
import json
import subprocess
import os

st.set_page_config(page_title="Etelän Pikajunan Olut Skanneri", layout="wide", page_icon="🍺")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@400;700;800&display=swap');

html, body, [class*="css"], .stApp {
    font-family: 'Syne', sans-serif;
    background-color: #ffffff;
    color: #1a1a1a;
}

h1, h2, h3 { font-family: 'Syne', sans-serif; font-weight: 800; color: #1a1a1a; }

section[data-testid="stSidebar"] { background-color: #f5f5f5; }

div[data-testid="stMetric"] {
    background: #f9f6f0;
    border: 1px solid #e0d5c0;
    border-radius: 8px;
    padding: 1rem;
}

div[data-testid="stMetricValue"] {
    font-family: 'Space Mono', monospace;
    color: #c07000;
}
</style>
""", unsafe_allow_html=True)

st.markdown("# 🍺 Etelän Pikajunan Olut Skanneri")
st.markdown("**S-kaupat.fi** · Hintavertailu")
st.divider()

DATA_FILE = "beers.json"

@st.cache_data(show_spinner=False)
def load_data(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    df = pd.DataFrame(data)
    df = df.dropna(subset=["price_eur"])
    df["volume_ml"] = df["volume_ml"].fillna(0)
    return df

col_scrape, _ = st.columns([1, 3])
with col_scrape:
    if st.button("🔄 Hae tuoreimmat tiedot", use_container_width=True):
        with st.spinner("Selataan s-kaupat.fi..."):
            result = subprocess.run(["python", "scraper.py"], capture_output=True, text=True)
            if result.returncode == 0:
                st.success("Valmis!")
                st.cache_data.clear()
            else:
                st.error(f"Virhe:\n{result.stderr}")

if not os.path.exists(DATA_FILE):
    st.warning("Ei dataa — klikkaa **Hae tuoreimmat tiedot** aloittaaksesi.")
    st.stop()

df = load_data(DATA_FILE)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Tuotteita", len(df))
m2.metric("Brändejä", df["brand"].nunique())
m3.metric("Halvin (€/L)", f"€{df['price_per_liter'].dropna().min():.2f}")
m4.metric("Keskihinta (€/L)", f"€{df['price_per_liter'].dropna().mean():.2f}")

st.divider()
st.subheader("🔍 Suodattimet")
fc1, fc2, fc3 = st.columns(3)

with fc1:
    brands = sorted(df["brand"].unique())
    selected_brands = st.multiselect("Brändi", brands, placeholder="Kaikki brändit")

with fc2:
    max_price = float(df["price_eur"].max())
    price_range = st.slider("Enimmäishinta (€)", 0.0, max_price, max_price, step=0.5)

with fc3:
    vol_options = sorted([int(v) for v in df["volume_ml"].dropna().unique() if v > 0])
    selected_vols = st.multiselect("Tilavuus (ml)", vol_options, placeholder="Kaikki koot")

filtered = df.copy()
if selected_brands:
    filtered = filtered[filtered["brand"].isin(selected_brands)]
filtered = filtered[filtered["price_eur"] <= price_range]
if selected_vols:
    filtered = filtered[filtered["volume_ml"].isin(selected_vols)]

st.caption(f"Näytetään **{len(filtered)}** tuotetta")
st.divider()

chart1, chart2 = st.columns(2)

with chart1:
    st.subheader("Hinta per litra brändeittäin")
    brand_avg = (
        filtered.dropna(subset=["price_per_liter"])
        .groupby("brand")["price_per_liter"]
        .mean()
        .sort_values()
        .head(20)
        .reset_index()
    )
    fig1 = px.bar(
        brand_avg, x="price_per_liter", y="brand", orientation="h",
        labels={"price_per_liter": "€/L", "brand": ""},
        color="price_per_liter",
        color_continuous_scale=["#f5c842", "#e07010", "#a03000"],
    )
    fig1.update_layout(
        paper_bgcolor="#ffffff", plot_bgcolor="#fafafa",
        font_color="#1a1a1a", coloraxis_showscale=False,
        margin=dict(l=0, r=0, t=10, b=0),
    )
    fig1.update_xaxes(gridcolor="#eeeeee")
    st.plotly_chart(fig1, use_container_width=True)

with chart2:
    st.subheader("Hinta vs. tilavuus")
    scatter_df = filtered.dropna(subset=["price_eur", "volume_ml"])
    scatter_df = scatter_df[scatter_df["volume_ml"] > 0]
    fig2 = px.scatter(
        scatter_df, x="volume_ml", y="price_eur",
        hover_name="name", color="brand",
        labels={"volume_ml": "Tilavuus (ml)", "price_eur": "Hinta (€)"},
    )
    fig2.update_layout(
        paper_bgcolor="#ffffff", plot_bgcolor="#fafafa",
        font_color="#1a1a1a", showlegend=False,
        margin=dict(l=0, r=0, t=10, b=0),
    )
    fig2.update_xaxes(gridcolor="#eeeeee")
    fig2.update_yaxes(gridcolor="#eeeeee")
    st.plotly_chart(fig2, use_container_width=True)

st.subheader("💰 Parhaat hinnat (€/L)")
best = (
    filtered.dropna(subset=["price_per_liter"])
    .sort_values("price_per_liter")
    .head(20)[["name", "brand", "price_eur", "volume_ml", "price_per_liter"]]
    .rename(columns={
        "name": "Tuote", "brand": "Brändi",
        "price_eur": "Hinta (€)", "volume_ml": "Tilavuus (ml)",
        "price_per_liter": "€/L"
    })
    .reset_index(drop=True)
)
st.dataframe(best, use_container_width=True, hide_index=True)

with st.expander("Kaikki tuotteet"):
    st.dataframe(
        filtered[["name", "brand", "price_eur", "volume_ml", "price_per_liter"]]
        .rename(columns={
            "name": "Tuote", "brand": "Brändi",
            "price_eur": "Hinta (€)", "volume_ml": "Tilavuus (ml)",
            "price_per_liter": "€/L"
        })
        .reset_index(drop=True),
        use_container_width=True,
        hide_index=True,
    )
