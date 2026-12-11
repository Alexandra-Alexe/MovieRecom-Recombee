"""Cold-start recommendation strategies.

Two strategies for the situations where collaborative filtering has no
signal to work with:

1. User cold-start: a brand-new user without any interaction history.
   Returns globally popular, highly rated movies sorted by the
   precomputed `weighted_rating` property.
2. Item cold-start: a source movie, possibly without any ratings.
   Returns content-based similar movies, driven purely by item
   properties including the LLM-generated attributes.

Both functions return a flat list of movie dicts (one per recommended
item, with a `movieId` key added), so callers such as the recommender
engine and the frontend can consume them directly.
"""

from recombee_api_client.api_requests import (
    RecommendItemsToItem,
    RecommendItemsToUser,
)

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


def flatten_recomms(response):
    """Flatten a Recombee recommendation response to a list of dicts.

    Each returned dict holds the item's requested properties plus a
    `movieId` key, so the result is directly usable for display.
    """
    items = []
    for item in response["recomms"]:
        values = dict(item.get("values", {}))
        values["movieId"] = item["id"]
        items.append(values)
    return items


def recommend_for_new_user(client, user_id="demo_new_user", count=10):
    """User cold-start: globally popular, highly rated movies.

    No interaction data is used. Items are sorted by the precomputed
    `weighted_rating` property, so a brand-new user still receives a
    sensible, high-quality list.
    """
    response = client.send(
        RecommendItemsToUser(
            str(user_id),
            count,
            cascade_create=True,
            logic="recombee:custom-sort",
            booster="'weighted_rating'",
            return_properties=True,
            included_properties=DISPLAY_PROPERTIES,
        )
    )
    return flatten_recomms(response)


def recommend_similar_movies(client, item_id, user_id=None, count=10):
    """Item cold-start / content-based similar movies for a source movie.

    Uses `recombee:similar-properties`, which relies on item properties
    (genres, tags, and the LLM attributes) as the primary data source.
    Works even for a movie with no ratings, because no interaction data
    is required.
    """
    response = client.send(
        RecommendItemsToItem(
            str(item_id),
            str(user_id) if user_id is not None else None,
            count,
            logic="recombee:similar-properties",
            return_properties=True,
            included_properties=DISPLAY_PROPERTIES,
        )
    )
    return flatten_recomms(response)
