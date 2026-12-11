"""Prepare the rating subset to import into Recombee and pick cold-start items.

Selects complete user histories within an 80,000-rating budget, favoring
users who rated less popular movies (for interaction diversity), and
excludes users already present in Recombee. Movies left without any
rating after the planned import become the cold-start candidates.

Writes:
- data/processed/recombee_ratings.csv  (ratings to import)
- data/processed/cold_start_items.csv  (movies intentionally left cold)
"""

from pathlib import Path
import os

import pandas as pd
from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import ListUsers, ListUserRatings

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/final"
OUTPUT = ROOT / "data/processed"

MAX_RATINGS = 80_000
MIN_HISTORY = 10
MAX_HISTORY = 100

# Load datasets
movies = pd.read_csv(DATA / "movies_enriched.csv")
ratings = pd.read_csv(DATA / "ratings_subset.csv.gz")

# Read existing Recombee ratings
load_dotenv(ROOT / ".env", override=True)

assert os.environ["RECOMBEE_DB_NAME"] == "upb-univ-prod"

client = RecombeeClient(
    os.environ["RECOMBEE_DB_NAME"],
    os.environ["RECOMBEE_PRIVATE_TOKEN"],
    region=Region.EU_WEST
)

existing_users = client.send(ListUsers())
existing_items = set()

for user in existing_users:
    for rating in client.send(ListUserRatings(user)):
        existing_items.add(int(rating["itemId"]))

# Exclude existing Recombee users
ratings = ratings[
    ~ratings["userId"].astype(str).isin(existing_users)
]

# Select eligible users
activity = ratings.groupby("userId").size()

eligible = activity[
    activity.between(MIN_HISTORY, MAX_HISTORY)
]

eligible_ratings = ratings[
    ratings["userId"].isin(eligible.index)
].copy()

# Calculate movie rarity
movie_frequency = eligible_ratings.groupby("movieId").size()

eligible_ratings["rarity"] = (
    1.0 / eligible_ratings["movieId"].map(movie_frequency)
)

# Prioritize users who rated less popular movies
user_scores = eligible_ratings.groupby("userId")["rarity"].mean()

ranked_users = user_scores.sort_values(
    ascending=False,
    kind="stable"
).index

# Select complete user histories within budget
selected_users = []
total_ratings = 0

for user in ranked_users:
    count = int(eligible.loc[user])

    if total_ratings + count <= MAX_RATINGS:
        selected_users.append(user)
        total_ratings += count

    if total_ratings == MAX_RATINGS:
        break

# Extract selected ratings
selected = ratings[
    ratings["userId"].isin(selected_users)
].copy()

selected = selected.sort_values(
    ["userId", "timestamp", "movieId"]
)

# Identify movies with ratings
selected_items = set(selected["movieId"])

covered_items = selected_items | existing_items

# Automatically identify cold-start candidates
cold_items = movies[
    ~movies["movieId"].isin(covered_items)
].copy()

cold_items = cold_items.sort_values("movieId")

cold_ids = set(cold_items["movieId"])

# Validation
assert len(selected) <= MAX_RATINGS
assert len(selected) == total_ratings
assert not selected["movieId"].isin(cold_ids).any()
assert not cold_ids.intersection(existing_items)

assert len(covered_items.intersection(set(movies["movieId"]))) + len(cold_items) == len(movies)

# Save results
OUTPUT.mkdir(parents=True, exist_ok=True)

selected.to_csv(
    OUTPUT / "recombee_ratings.csv",
    index=False
)

cold_items.to_csv(
    OUTPUT / "cold_start_items.csv",
    index=False
)

# Coverage statistics
covered_catalog = movies["movieId"].isin(covered_items).sum()

print("\nRECOMBEE DATA PREPARATION")
print("=" * 50)

print("Selected ratings:", len(selected))
print("Selected users:", selected["userId"].nunique())
print("Movies with selected ratings:", len(selected_items))

print("Movies with existing Recombee ratings:",
      len(existing_items))

print("Total movies covered after planned import:",
      covered_catalog)

print("Catalog coverage:",
      round(covered_catalog / len(movies) * 100, 2),
      "%")

print("Cold-start candidates:", len(cold_items))

print("\nCOLD-START POPULARITY DISTRIBUTION")
print(cold_items["popularity_group"].value_counts().sort_index())

print("\nCOLD-START METADATA AVAILABILITY")
print("With original tags:",
      cold_items["tags"].fillna("").str.strip().ne("").sum())

print("With Gemini attributes:",
      (cold_items["attribute_count"] > 0).sum())

print("\nCOLD-START MOVIES (FIRST 20)")
print(cold_items[
    ["movieId", "title", "popularity_group"]
].head(20).to_string(index=False))

print("\nRATING DISTRIBUTION")
print(selected["rating"].value_counts().sort_index())

print("\nPREPARATION COMPLETE")
