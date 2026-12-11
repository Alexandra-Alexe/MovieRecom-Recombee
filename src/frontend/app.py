"""Streamlit demo for the hybrid movie recommender.

Run from the project root:
    streamlit run src/frontend/app.py

Three views:
- Pentru tine: recommendations for a user (auto-detects history ->
  personalized hybrid, or cold-start -> popular).
- Filme similare: content-based "more like this" for a chosen movie
  (also demonstrates item cold-start).
- Cum funcționează: side-by-side proof that the system uses both
  collaborative and content-based signals.
"""

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from recommender import engine as core  # noqa: E402
from posters import get_poster, tmdb_enabled  # noqa: E402

CATALOG = ROOT / "data/final/movies_enriched.csv"

st.set_page_config(page_title="Recomandări de filme", page_icon="🎬", layout="wide")


# ----------------------------- data & client -----------------------------
@st.cache_resource
def get_client():
    return core.get_client()


@st.cache_data
def load_catalog():
    df = pd.read_csv(
        CATALOG,
        usecols=["movieId", "title", "year", "genres"],
        dtype={"movieId": str},
    )
    df["label"] = df["title"]
    return df.sort_values("title").reset_index(drop=True)


# ----------------------------- UI helpers --------------------------------
def _chips(value, limit=4):
    """Render a set-like property value as short text."""
    if isinstance(value, (list, tuple)):
        items = list(value)
    elif isinstance(value, str):
        items = [value]
    else:
        return ""
    items = [str(i) for i in items if i][:limit]
    return " · ".join(items)


def movie_card(movie):
    """Render a single movie as a poster card."""
    title = movie.get("title", movie.get("movieId", ""))
    poster = get_poster(movie.get("movieId"), title)
    st.image(poster, use_container_width=True)
    st.markdown(f"**{title}**")
    genres = _chips(movie.get("genres"), limit=3)
    if genres:
        st.caption(f"🎭 {genres}")
    themes = _chips(movie.get("themes"), limit=3)
    if themes:
        st.caption(f"💡 {themes}")
    rating = movie.get("avg_rating")
    if isinstance(rating, (int, float)):
        st.caption(f"⭐ {rating:.2f}")


def show_grid(movies, cols=5):
    """Render a list of movies in a responsive grid of poster cards."""
    if not movies:
        st.info("Nicio recomandare returnată.")
        return
    for start in range(0, len(movies), cols):
        row = movies[start:start + cols]
        columns = st.columns(cols)
        for col, movie in zip(columns, row):
            with col:
                movie_card(movie)


# ------------------------------- sidebar ---------------------------------
st.sidebar.title("🎬 Recomandări de filme")
st.sidebar.caption("Sistem hibrid cu Recombee + atribute LLM (Gemini)")
count = st.sidebar.slider("Număr de recomandări", 5, 20, 10, step=5)
if not tmdb_enabled():
    st.sidebar.info(
        "Afișare cu postere placeholder. Adaugă `TMDB_API_KEY` în `.env` "
        "pentru postere reale."
    )

client = get_client()
catalog = load_catalog()

tab_user, tab_similar, tab_how = st.tabs(
    ["👤 Pentru tine", "🎞️ Filme similare", "🔬 Cum funcționează"]
)


# --------------------------- tab: for a user -----------------------------
with tab_user:
    st.subheader("Recomandări pentru un utilizator")
    st.write(
        "Introdu un ID de utilizator. Dacă are istoric, primește recomandări "
        "personalizate (hibrid). Dacă nu, primește filme populare (cold-start)."
    )
    col_a, col_b = st.columns([2, 1])
    with col_a:
        user_id = st.text_input("ID utilizator", value="173499")
    with col_b:
        st.write("")
        st.write("")
        go = st.button("Recomandă", type="primary", use_container_width=True)

    if go and user_id.strip():
        with st.spinner("Se generează recomandările..."):
            strategy, movies = core.recommend(client, user_id.strip(), count)
        if strategy == "personalized":
            st.success(
                f"Utilizatorul **{user_id}** are istoric → recomandări "
                f"**personalizate (hibrid)**."
            )
        else:
            st.warning(
                f"Utilizatorul **{user_id}** nu are istoric → **cold-start**: "
                f"filme populare și bine cotate."
            )
        show_grid(movies, cols=5)


# -------------------------- tab: similar movies --------------------------
with tab_similar:
    st.subheader("Filme similare (content-based)")
    st.write(
        "Alege un film. Recomandările se bazează pe atributele de conținut "
        "(gen, teme, ton — inclusiv cele generate de LLM). Funcționează și "
        "pentru filme fără niciun rating (item cold-start)."
    )
    choice = st.selectbox(
        "Film sursă",
        options=catalog["movieId"],
        format_func=lambda mid: catalog.loc[catalog["movieId"] == mid, "label"].iloc[0],
    )
    if st.button("Găsește filme similare", type="primary"):
        src_title = catalog.loc[catalog["movieId"] == choice, "title"].iloc[0]
        st.markdown(f"Similare cu: **{src_title}**")
        with st.spinner("Se caută filme similare..."):
            movies = core.recommend_similar(client, choice, count=count)
        show_grid(movies, cols=5)


# ---------------------------- tab: how it works --------------------------
with tab_how:
    st.subheader("Hibrid: colaborativ + content-based")
    st.write(
        "Sistemul folosește **ambele** semnale. Mai jos, aceeași platformă "
        "produce trei comportamente diferite, ca dovadă."
    )

    st.markdown("#### 1. Content-based — atributele LLM")
    st.caption(
        "Film fără a te baza pe comportament: recomandările vin din teme/ton/gen."
    )
    demo_item = st.selectbox(
        "Film pentru demonstrația content-based",
        options=catalog["movieId"],
        format_func=lambda mid: catalog.loc[catalog["movieId"] == mid, "label"].iloc[0],
        key="how_item",
    )

    st.markdown("#### 2. Colaborativ — personalizat pe utilizator")
    st.caption("Doi utilizatori diferiți primesc liste diferite, după gusturi.")
    col1, col2 = st.columns(2)
    with col1:
        u1 = st.text_input("Utilizator A", value="173499", key="how_u1")
    with col2:
        u2 = st.text_input("Utilizator B", value="67382", key="how_u2")

    if st.button("Rulează demonstrația", type="primary"):
        st.markdown("##### Content-based (teme similare)")
        with st.spinner("..."):
            sim = core.recommend_similar(client, demo_item, count=5)
        show_grid(sim, cols=5)

        st.divider()
        st.markdown("##### Personalizat — Utilizator A vs. Utilizator B")
        ca, cb = st.columns(2)
        with ca:
            st.markdown(f"**Utilizator {u1}**")
            _, ma = core.recommend(client, u1.strip(), 5)
            show_grid(ma, cols=1)
        with cb:
            st.markdown(f"**Utilizator {u2}**")
            _, mb = core.recommend(client, u2.strip(), 5)
            show_grid(mb, cols=1)
        st.info(
            "Liste diferite per utilizator = semnal colaborativ. "
            "Similaritate pe teme fără rating = semnal content-based. "
            "Împreună = sistem hibrid."
        )
