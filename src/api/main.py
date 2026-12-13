"""API FastAPI pentru demo-ul sistemului de recomandare filme.

Rulare din rădăcina proiectului:
    uvicorn src.api.main:app --reload
apoi deschide http://localhost:8000

Backend-ul NU reimplementează recomandarea: apelează `recommender.engine`
(Recombee). Ce adaugă este EXPLICAȚIA fiecărei recomandări, calculată din
datele reale: atribute comune (catalog) și statistici din ratinguri.
"""

import ast
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "src" / "frontend"))  # pentru posters.py

from recommender import engine as core  # noqa: E402
from posters import get_poster  # noqa: E402

CATALOG = ROOT / "data/final/movies_enriched.csv"
# Ratingurile care chiar sunt în Recombee (setul importat de
# prepare_ratings.py / import_ratings.py), ca statisticile și cazurile
# cold-start din demo să fie consistente cu ce vede utilizatorul.
RATINGS = ROOT / "data/final/recombee_ratings.csv"
EXAMPLES = ROOT / "data/final/demo_examples.json"
WEB = ROOT / "src/frontend/web"

ATTR_COLS = ["genres", "themes", "tone", "style", "pace", "setting", "audience", "keywords"]


# ------------------------------- date ------------------------------------
def to_items(value):
    """Transformă o celulă (listă, 'a|b', "['a','b']", 'a, b') în listă de str."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if isinstance(value, (list, tuple, set)):
        items = list(value)
    else:
        s = str(value).strip()
        if not s:
            return []
        if s[0] in "[(":
            try:
                items = list(ast.literal_eval(s))
            except Exception:
                items = re.split(r"[|,;]", s.strip("[]()"))
        else:
            items = re.split(r"[|,;]", s)
    out = []
    for i in items:
        t = str(i).strip().strip("'\"").lower()
        if t and t != "(no genres listed)":
            out.append(t)
    return out


def cap(s):
    return s[:1].upper() + s[1:]


catalog = pd.read_csv(CATALOG, dtype={"movieId": str})
COLS = [c for c in ATTR_COLS if c in catalog.columns]
MOVIES = {}
for r in catalog.to_dict("records"):
    year = r.get("year")
    MOVIES[r["movieId"]] = {
        "title": r["title"],
        "year": int(year) if year == year and year is not None else None,
        "attrs": {c: set(to_items(r.get(c))) for c in COLS},
    }

ratings = pd.read_csv(
    RATINGS, usecols=["userId", "movieId", "rating"],
    dtype={"userId": str, "movieId": str},
)
N_RATINGS = ratings.groupby("movieId").size().to_dict()
AVG = ratings.groupby("movieId")["rating"].mean().to_dict()
BY_USER = {u: g for u, g in ratings.groupby("userId")}
BY_MOVIE = {m: dict(zip(g["userId"], g["rating"])) for m, g in ratings.groupby("movieId")}
LIKERS = {m: {u for u, r in d.items() if r >= 4} for m, d in BY_MOVIE.items()}

# Filme din catalog fără niciun rating în setul importat (item cold-start).
COLD_IDS = [mid for mid in MOVIES if mid not in N_RATINGS]

client = core.get_client()
app = FastAPI(title="Sistem recomandare filme")


# ----------------------------- utilitare ---------------------------------
def card(mid):
    m = MOVIES.get(mid)
    if not m:
        return None
    return {
        "movieId": mid,
        "title": m["title"],
        "year": m["year"],
        "genres": [cap(g) for g in sorted(m["attrs"].get("genres", []))],
        "n_ratings": int(N_RATINGS.get(mid, 0)),
        "avg": round(float(AVG[mid]), 2) if mid in AVG else None,
    }


def add_posters(cards):
    if not cards:
        return
    with ThreadPoolExecutor(8) as ex:
        urls = list(ex.map(lambda c: get_poster(c["movieId"], c["title"]), cards))
    for c, u in zip(cards, urls):
        c["poster"] = u


def shared_attrs(a, b):
    out = []
    for c in COLS:
        for v in sorted(MOVIES[a]["attrs"][c] & MOVIES[b]["attrs"][c]):
            out.append({"kind": c, "value": cap(v)})
    return out


def grouped_attrs(mid):
    return {c: [cap(v) for v in sorted(MOVIES[mid]["attrs"][c])] for c in COLS}


def rec_ids(movies):
    ids = []
    for m in movies or []:
        mid = str(m.get("movieId") if isinstance(m, dict) else m)
        if mid in MOVIES:
            ids.append(mid)
    return ids


# ------------------------------ endpoint-uri -----------------------------
@app.get("/api/examples")
def examples():
    if EXAMPLES.exists():
        return json.loads(EXAMPLES.read_text(encoding="utf-8"))
    return {"users": [{"id": "173499"}, {"id": "67382"}], "movies": [], "cold_movies": []}


@app.get("/api/search")
def search(q: str = Query("", min_length=1), limit: int = 8):
    ql = q.strip().lower()
    hits = [(mid, m) for mid, m in MOVIES.items() if ql in m["title"].lower()]
    hits.sort(key=lambda t: (not t[1]["title"].lower().startswith(ql), -N_RATINGS.get(t[0], 0)))
    return [{"movieId": mid, "title": m["title"], "year": m["year"]} for mid, m in hits[:limit]]


@app.get("/api/similar")
def similar(movie_id: str, count: int = Query(10, ge=1, le=30), only_unrated: bool = False):
    if movie_id not in MOVIES:
        raise HTTPException(404, "Film necunoscut")
    if only_unrated:
        # Item cold-start: dintre filmele fără niciun rating, le alegem pe
        # cele mai apropiate de sursă după numărul de atribute comune.
        # Recombee tinde să întoarcă filme populare, deci nu ne bazăm pe el
        # aici, ci clasificăm direct catalogul cold-start pe conținut.
        scored = []
        for mid in COLD_IDS:
            if mid == movie_id:
                continue
            shared = shared_attrs(movie_id, mid)
            if shared:
                scored.append((len(shared), mid, shared))
        scored.sort(key=lambda t: -t[0])
        ids = [(mid, shared) for _, mid, shared in scored[:count]]
    else:
        # Cerem o rezervă peste `count`: filmul sursă și eventualele filme
        # din afara catalogului sunt eliminate la filtrare, așa că o marjă
        # evită să întoarcem mai puține decât s-au cerut.
        raw = [i for i in rec_ids(core.recommend_similar(client, movie_id, count=count + 5))
               if i != movie_id]
        ids = [(mid, shared_attrs(movie_id, mid)) for mid in raw]

    results = []
    for mid, shared in ids:
        c = card(mid)
        c["shared"] = shared
        c["cold_item"] = c["n_ratings"] == 0
        results.append(c)
        if len(results) >= count:
            break
    source = card(movie_id)
    source["attrs"] = grouped_attrs(movie_id)
    add_posters([source] + results)
    return {"source": source, "results": results}


def fans_stat(liked_id, rec_id, uid):
    likers = LIKERS.get(liked_id, set()) - {uid}
    seen = [r for u, r in BY_MOVIE.get(rec_id, {}).items() if u in likers]
    if len(seen) >= 2:
        return {"liked": int(sum(r >= 4 for r in seen)), "of": len(seen)}
    return None


@app.get("/api/user")
def user(user_id: str, count: int = Query(10, ge=1, le=30)):
    uid = user_id.strip()
    if not uid:
        raise HTTPException(400, "ID lipsă")
    strategy, movies = core.recommend(client, uid, count)
    ids = rec_ids(movies)
    cards = [card(i) for i in ids]
    hist = BY_USER.get(uid)

    if strategy != "personalized" or hist is None:
        add_posters(cards)
        return {
            "strategy": "cold_start",
            "user": {"id": uid, "n_ratings": 0},
            "rows": [{
                "kind": "popular",
                "title": "Populare și bine cotate",
                "subtitle": "Utilizator fără istoric: arătăm ce apreciază majoritatea",
                "movies": cards,
            }],
        }

    hist = hist[hist["movieId"].isin(MOVIES.keys())]
    thr = 4.5 if (hist["rating"] >= 4.5).sum() >= 3 else 4.0
    liked = (hist[hist["rating"] >= thr]
             .assign(n=lambda d: d["movieId"].map(N_RATINGS))
             .sort_values(["rating", "n"], ascending=False).head(8))
    liked_ids = list(liked["movieId"])
    liked_rating = dict(zip(liked["movieId"], liked["rating"]))

    groups, other = {}, []
    for mid, c in zip(ids, cards):
        best, best_shared = None, []
        for lid in liked_ids:
            sh = shared_attrs(lid, mid)
            if len(sh) > len(best_shared):
                best, best_shared = lid, sh
        if best is None:
            other.append(c)
            continue
        c["shared"] = best_shared
        c["fans"] = fans_stat(best, mid, uid)
        groups.setdefault(best, []).append(c)

    rows = []
    for lid, cs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        rows.append({
            "kind": "because",
            "title": f"Pentru că ți-a plăcut {MOVIES[lid]['title']}",
            "subtitle": f"Notat de tine cu {liked_rating[lid]:g} din 5",
            "movies": cs,
        })
    if other:
        rows.append({"kind": "other", "title": "Alte recomandări pentru tine",
                     "subtitle": "Alese pe baza utilizatorilor cu gusturi apropiate", "movies": other})

    genre_count = {}
    for mid in hist[hist["rating"] >= 4]["movieId"]:
        for g in MOVIES[mid]["attrs"].get("genres", []):
            genre_count[g] = genre_count.get(g, 0) + 1
    top_genres = [cap(g) for g, _ in sorted(genre_count.items(), key=lambda kv: -kv[1])[:3]]
    favs = [dict(card(m), rating=float(liked_rating[m])) for m in liked_ids[:4]]

    add_posters(cards + favs)  # cardurile din rânduri sunt aceleași obiecte ca în `cards`
    return {
        "strategy": "personalized",
        "user": {"id": uid, "n_ratings": int(len(hist)),
                 "avg": round(float(hist["rating"].mean()), 2),
                 "top_genres": top_genres, "favorites": favs},
        "rows": rows,
    }


app.mount("/", StaticFiles(directory=WEB, html=True), name="web")