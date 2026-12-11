"""Movie poster resolution for the demo frontend.

Returns a poster image URL for a given movieId. If a TMDB API key is
configured in .env (TMDB_API_KEY), fetches the real poster via the TMDB
API using the movieId -> tmdbId map. Otherwise, falls back to a
generated placeholder image so the demo always renders something.

Results are cached per movieId for the session, so each movie is looked
up at most once.
"""

import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
LINKS = ROOT / "data/final/movie_links.csv"

TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w342"
PLACEHOLDER_BASE = "https://placehold.co/342x513"
# A pleasant palette; color is picked deterministically per movie.
PALETTE = ["1f2a44", "2d3a66", "3b2d5e", "4a2d4d", "26424a", "3a3f2d", "4d3326"]

load_dotenv(ROOT / ".env", override=True)
_TMDB_KEY = os.getenv("TMDB_API_KEY")


@lru_cache(maxsize=1)
def _tmdb_map():
    """Return {movieId(str): tmdbId(str)} from the subset links file."""
    if not LINKS.exists():
        return {}
    df = pd.read_csv(LINKS, dtype={"movieId": str, "tmdbId": "Int64"})
    df = df.dropna(subset=["tmdbId"])
    return {row.movieId: str(int(row.tmdbId)) for row in df.itertuples()}


def _placeholder(movie_id, title):
    """Build a deterministic colored placeholder poster URL."""
    color = PALETTE[hash(str(movie_id)) % len(PALETTE)]
    text = quote((title or "Movie")[:40].replace(" ", "+"))
    return f"{PLACEHOLDER_BASE}/{color}/ffffff/png?text={text}"


@lru_cache(maxsize=4096)
def _tmdb_poster(tmdb_id):
    """Fetch poster URL from TMDB for a tmdbId, or None on failure."""
    try:
        resp = requests.get(
            f"https://api.themoviedb.org/3/movie/{tmdb_id}",
            params={"api_key": _TMDB_KEY},
            timeout=6,
        )
        resp.raise_for_status()
        path = resp.json().get("poster_path")
        return f"{TMDB_IMAGE_BASE}{path}" if path else None
    except requests.RequestException:
        return None


def get_poster(movie_id, title=""):
    """Return a poster image URL for the given movieId.

    Uses a real TMDB poster when a key is configured and available,
    otherwise a generated placeholder. Never raises; always returns a
    usable URL.
    """
    if _TMDB_KEY:
        tmdb_id = _tmdb_map().get(str(movie_id))
        if tmdb_id:
            url = _tmdb_poster(tmdb_id)
            if url:
                return url
    return _placeholder(movie_id, title)


def tmdb_enabled():
    """True if a TMDB key is configured (for a frontend hint)."""
    return bool(_TMDB_KEY)
