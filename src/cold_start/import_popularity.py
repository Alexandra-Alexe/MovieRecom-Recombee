"""Add popularity properties to the Recombee catalog.

Computes a Bayesian weighted rating per movie from avg_rating and
rating_count, then sets avg_rating, rating_count and weighted_rating as
item properties on all 5,000 movies. The weighted_rating property powers
the user cold-start recommendations.
"""

from pathlib import Path
import os

import pandas as pd
from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import (
    AddItemProperty,
    ListItemProperties,
    ListItems,
    SetItemValues,
    GetItemValues,
    Batch
)

ROOT = Path(__file__).resolve().parents[2]

# Connect to Recombee
load_dotenv(ROOT / ".env", override=True)

assert os.environ["RECOMBEE_DB_NAME"] == "upb-univ-prod"
assert os.environ["RECOMBEE_REGION"] == "eu-west"

client = RecombeeClient(
    os.environ["RECOMBEE_DB_NAME"],
    os.environ["RECOMBEE_PRIVATE_TOKEN"],
    region=Region.EU_WEST
)

# Load movie statistics
movies = pd.read_csv(
    ROOT / "data/final/movies_enriched.csv",
    dtype={"movieId": str}
)

assert len(movies) == 5000
assert movies["movieId"].is_unique
assert movies["avg_rating"].between(0.5, 5).all()
assert movies["rating_count"].gt(0).all()

# Calculate Bayesian weighted rating
v = movies["rating_count"]
R = movies["avg_rating"]

C = (v * R).sum() / v.sum()
m = v.quantile(0.75)

movies["weighted_rating"] = (
    (v * R + m * C) / (v + m)
)

# Verify existing catalog
existing_items = set(client.send(ListItems()))

assert set(movies["movieId"]).issubset(existing_items)

# Define new properties
properties = {
    "avg_rating": "double",
    "rating_count": "int",
    "weighted_rating": "double"
}

existing = {
    prop["name"]: prop["type"]
    for prop in client.send(ListItemProperties())
}

for name, kind in properties.items():
    if name in existing:
        if existing[name] != kind:
            raise ValueError(f"Incorrect type for {name}")

        print(f"Already exists: {name}")
    else:
        client.send(AddItemProperty(name, kind))
        print(f"Created: {name}")

# Update existing movies
BATCH_SIZE = 100
updated = 0

for start in range(0, len(movies), BATCH_SIZE):

    batch = movies.iloc[start:start + BATCH_SIZE]

    requests = [
        SetItemValues(
            row.movieId,
            {
                "avg_rating": float(row.avg_rating),
                "rating_count": int(row.rating_count),
                "weighted_rating": float(row.weighted_rating)
            },
            cascade_create=False
        )
        for row in batch.itertuples(index=False)
    ]

    results = client.send(Batch(requests))

    assert len(results) == len(requests)

    for result in results:
        if not 200 <= int(result["code"]) < 300:
            raise RuntimeError(result)

        updated += 1

    print(f"Updated movies: {updated}/5000", flush=True)

# Verify highest-ranked movie
top_movie = movies.nlargest(1, "weighted_rating").iloc[0]

values = client.send(
    GetItemValues(top_movie["movieId"])
)

print("\nVERIFICATION")
print("Title:", values["title"])
print("Average rating:", values["avg_rating"])
print("Rating count:", values["rating_count"])
print("Weighted rating:", values["weighted_rating"])

print("\nPOPULARITY IMPORT COMPLETE")
