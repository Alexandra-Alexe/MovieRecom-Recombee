
from recombee_api_client.api_requests import (
    RecommendItemsToUser,
    RecommendItemsToItem
)


def recommend_for_new_user(client, user_id, count=10):
    """Recommend popular and highly rated movies."""

    return client.send(
        RecommendItemsToUser(
            str(user_id),
            count,
            cascade_create=True,
            logic="recombee:custom-sort",
            booster="'weighted_rating'",
            return_properties=True,
            included_properties=[
                "title",
                "year",
                "genres",
                "avg_rating",
                "rating_count",
                "weighted_rating"
            ]
        )
    )


def recommend_similar_movies(
    client, item_id, user_id=None, count=10
):
    """Recommend movies based on content similarity."""

    return client.send(
        RecommendItemsToItem(
            str(item_id),
            user_id,
            count,
            logic="recombee:similar-properties",
            return_properties=True,
            included_properties=[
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
                "keywords"
            ]
        )
    )
