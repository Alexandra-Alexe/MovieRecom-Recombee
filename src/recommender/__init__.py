"""Hybrid movie recommendation package."""

from .engine import (
    get_client,
    has_history,
    recommend,
    recommend_for_new_user,
    recommend_for_user,
    recommend_similar,
)

__all__ = [
    "get_client",
    "has_history",
    "recommend",
    "recommend_for_new_user",
    "recommend_for_user",
    "recommend_similar",
]
