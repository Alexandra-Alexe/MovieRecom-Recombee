"""Hybrid movie recommendation engine.

Thin layer over the Recombee hybrid engine. Exposes a small, stable API
used by the Streamlit demo. Covers three cases:

1. Known user with interaction history -> personalized hybrid
   recommendations (collaborative filtering + content-based ensemble).
2. New user without history (user cold-start) -> globally popular,
   highly rated movies.
3. A source movie -> content-based similar movies, driven purely by item
   properties including the LLM-generated attributes (item cold-start /
   "more like this").

The personalized case is defined here. The two cold-start cases reuse
the strategies in `cold_start.recommendations`, so the engine and the
cold-start module share a single implementation.

Recombee's `recombee:personal` logic is a hybrid ensemble (collaborative
filtering + content-based), so the personalized case is genuinely
hybrid. The similar-properties logic used by the cold-start module relies
on item properties as the primary data source, which are the LLM
attributes here.
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import (
    ListUserRatings,
    RecommendItemsToUser,
)

ROOT = Path(__file__).resolve().parents[2]

# Reuse the cold-start strategies written in the cold_start package.
sys.path.insert(0, str(ROOT / "src" / "cold_start"))
from recommendations import (  # noqa: E402
    recommend_for_new_user,
    recommend_similar_movies,
)

REGIONS = {
    "eu-west": Region.EU_WEST,
    "us-west": Region.US_WEST,
    "ca-east": Region.CA_EAST,
    "ap-se": Region.AP_SE,
}

# Properties returned for display in the frontend.
DISPLAY_PROPERTIES = [
    "title",
    "year",
    "genres",
    "tags",
    "themes",
    "tone",
    "style",
    "pace",
    "setting",
    "audience",
    "keywords",
    "avg_rating",
    "rating_count",
    "weighted_rating",
]


def get_client():
    """Build a Recombee client from the .env configuration."""
    load_dotenv(ROOT / ".env", override=True)
    database = os.getenv("RECOMBEE_DB_NAME")
    token = os.getenv("RECOMBEE_PRIVATE_TOKEN")
    region = os.getenv("RECOMBEE_REGION")
    if database != "upb-univ-prod" or not token or region not in REGIONS:
        raise ValueError("Verifică baza de date, tokenul și regiunea din .env.")
    return RecombeeClient(database, token, region=REGIONS[region])


def _recomms(response):
    """Flatten a Recombee recommendation response to a list of dicts."""
    items = []
    for item in response["recomms"]:
        values = dict(item.get("values", {}))
        values["movieId"] = item["id"]
        items.append(values)
    return items


def has_history(client, user_id):
    """Return True if the user already has interactions in Recombee."""
    try:
        ratings = client.send(ListUserRatings(str(user_id)))
    except Exception:
        return False
    return len(ratings) > 0


def recommend_for_user(client, user_id, count=10):
    """Personalized hybrid recommendations for a user with history.

    Uses `recombee:personal`, the hybrid ensemble (collaborative
    filtering + content-based) tailored to the user's own tastes.
    Requires interaction data for the user; for a user without history,
    use recommend_for_new_user.
    """
    response = client.send(
        RecommendItemsToUser(
            str(user_id),
            count,
            logic="recombee:personal",
            return_properties=True,
            included_properties=DISPLAY_PROPERTIES,
        )
    )
    return _recomms(response)


def recommend_similar(client, item_id, user_id=None, count=10):
    """Content-based similar movies for a source movie (item cold-start).

    Delegates to the cold-start module so the similarity strategy lives
    in one place.
    """
    return recommend_similar_movies(client, item_id, user_id=user_id, count=count)


def recommend(client, user_id, count=10):
    """Pick the right strategy automatically for a given user.

    Returns a tuple (strategy, items) where strategy is "personalized"
    for users with history and "cold_start" otherwise. Lets the frontend
    stay simple while still demonstrating both behaviors. The cold-start
    branch reuses `recommend_for_new_user` from the cold_start module.
    """
    if has_history(client, user_id):
        return "personalized", recommend_for_user(client, user_id, count)
    return "cold_start", recommend_for_new_user(client, user_id, count)


if __name__ == "__main__":
    client = get_client()

    print("=" * 60)
    print("1. PERSONALIZED (user 173499, has history)")
    print("=" * 60)
    strategy, items = recommend(client, "173499", 10)
    print(f"strategy: {strategy}")
    for i, m in enumerate(items, 1):
        print(f"{i:2}. {m['title']} | {m.get('genres')}")

    print("\n" + "=" * 60)
    print("2. USER COLD-START (brand new user)")
    print("=" * 60)
    strategy, items = recommend(client, "demo_new_user_probe", 10)
    print(f"strategy: {strategy}")
    for i, m in enumerate(items, 1):
        wr = m.get("weighted_rating")
        print(f"{i:2}. {m['title']} | weighted_rating: {wr}")

    print("\n" + "=" * 60)
    print("3. CONTENT-BASED SIMILAR (movie 1258)")
    print("=" * 60)
    for i, m in enumerate(recommend_similar(client, "1258", count=10), 1):
        print(f"{i:2}. {m['title']} | themes: {m.get('themes')}")
