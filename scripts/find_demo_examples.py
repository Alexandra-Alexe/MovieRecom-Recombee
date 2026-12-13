"""Alege exemple bune pentru demo și le scrie în data/final/demo_examples.json.

    python scripts/find_demo_examples.py

- utilizatori: activi, cu gusturi (genuri preferate) cât mai diferite între ei;
- filme: cele mai cunoscute (multe ratinguri), cu atribute LLM;
- filme item cold-start: în catalog, cu atribute, dar fără niciun rating.

Verifică lista tipărită și editează JSON-ul dacă vrei alte alegeri.
"""

import itertools
import json
import re
import sys
from pathlib import Path

import pandas as pd

# Consola Windows folosește cp1252; forțăm UTF-8 pentru diacritice.
sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "data/final/movies_enriched.csv"
# Setul chiar importat în Recombee (nu subsetul complet), ca exemplele
# de utilizatori să fie cele care primesc recomandări personalizate.
RATINGS = ROOT / "data/final/recombee_ratings.csv"
OUT = ROOT / "data/final/demo_examples.json"


def genres_of(v):
    if not isinstance(v, str):
        return set()
    return {g.strip().strip("'\"[]").lower() for g in re.split(r"[|,;]", v) if g.strip()}


cat = pd.read_csv(CATALOG, dtype={"movieId": str})
rat = pd.read_csv(RATINGS, usecols=["userId", "movieId", "rating"], dtype={"userId": str, "movieId": str})

genres = dict(zip(cat["movieId"], cat["genres"].map(genres_of)))
n_rat = rat.groupby("movieId").size()

# --- utilizatori
active = rat.groupby("userId").size().sort_values(ascending=False).head(40)
profile = {}
for u in active.index:
    liked = rat[(rat["userId"] == u) & (rat["rating"] >= 4)]["movieId"]
    cnt = {}
    for m in liked:
        for g in genres.get(m, ()):
            cnt[g] = cnt.get(g, 0) + 1
    profile[u] = [g for g, _ in sorted(cnt.items(), key=lambda kv: -kv[1])[:5]]

best = min(
    itertools.combinations(active.index, 2),
    key=lambda p: len(set(profile[p[0]]) & set(profile[p[1]])) / max(1, len(set(profile[p[0]]) | set(profile[p[1]]))),
)
users = [{"id": u, "label": ", ".join(profile[u][:3])} for u in best]

print("Utilizatori cu gusturi diferite:")
for u in users:
    print(f"  {u['id']}  ({active[u['id']]} ratinguri)  preferă: {u['label']}")

# --- filme
has_attr = cat[cat["themes"].notna()] if "themes" in cat.columns else cat
known = (has_attr.assign(n=has_attr["movieId"].map(n_rat).fillna(0))
         .sort_values("n", ascending=False).head(8))
movies = [{"id": r.movieId, "title": r.title} for r in known.itertuples()]

cold = has_attr[~has_attr["movieId"].isin(n_rat.index)].head(6)
cold_movies = [{"id": r.movieId, "title": r.title} for r in cold.itertuples()]

print("\nFilme cunoscute:", *[m["title"] for m in movies], sep="\n  ")
print("\nFilme fără ratinguri (item cold-start):", *[m["title"] for m in cold_movies], sep="\n  ")

OUT.write_text(json.dumps({"users": users, "movies": movies, "cold_movies": cold_movies},
                          ensure_ascii=False, indent=2), encoding="utf-8")
print(f"\nScris în {OUT.relative_to(ROOT)}")
