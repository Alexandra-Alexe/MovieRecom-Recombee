
import pandas as pd
import numpy as np
from pathlib import Path

# =========================
# 1. CONFIGURATION
# =========================

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw" / "ml-32m"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

SUBSET_SIZE = 5000
MIN_MOVIE_RATINGS = 10
RANDOM_STATE = 42

# =========================
# 2. LOAD MOVIE STATISTICS
# =========================

movies = pd.read_csv(
    PROCESSED_DIR / "movie_statistics.csv"
)

eligible = movies[
    movies["rating_count"] >= MIN_MOVIE_RATINGS
].copy()

print("Eligible movies:", len(eligible))

# =========================
# 3. STRATIFIED SAMPLING
# =========================

# Combine average rating and popularity
eligible["stratum"] = (
    eligible["rating_group"].astype(str)
    + "_"
    + eligible["popularity_group"].astype(str)
)

stratum_counts = eligible["stratum"].value_counts()

# Proportional allocation
quotas = stratum_counts / len(eligible) * SUBSET_SIZE

allocation = np.floor(quotas).astype(int)

# Distribute remaining positions
remaining = SUBSET_SIZE - allocation.sum()

remainders = (quotas - allocation).sort_values(
    ascending=False
)

allocation.loc[remainders.index[:remaining]] += 1

# Sample independently from each stratum
rng = np.random.default_rng(RANDOM_STATE)

samples = []

for stratum, count in allocation.items():
    if count == 0:
        continue

    group = eligible[
        eligible["stratum"] == stratum
    ]

    sampled = group.sample(
        n=int(count),
        random_state=int(rng.integers(0, 2**32 - 1))
    )

    samples.append(sampled)

movies_subset = pd.concat(samples, ignore_index=True)

movies_subset = movies_subset.sort_values(
    "movieId"
).reset_index(drop=True)

assert len(movies_subset) == SUBSET_SIZE
assert movies_subset["movieId"].is_unique

selected_ids = set(movies_subset["movieId"])

# =========================
# 4. EXTRACT RATINGS
# =========================

print("\nExtracting ratings...")

ratings_path = PROCESSED_DIR / "ratings_subset.csv"

first_chunk = True
total_ratings = 0

for chunk in pd.read_csv(
    RAW_DIR / "ratings.csv",
    chunksize=1_000_000
):
    filtered = chunk[
        chunk["movieId"].isin(selected_ids)
    ].copy()

    filtered = filtered.dropna(
        subset=["userId", "movieId", "rating", "timestamp"]
    )

    filtered = filtered[
        filtered["rating"].between(0.5, 5)
    ]

    filtered.to_csv(
        ratings_path,
        mode="w" if first_chunk else "a",
        header=first_chunk,
        index=False
    )

    first_chunk = False
    total_ratings += len(filtered)

# =========================
# 5. EXTRACT AND CLEAN TAGS
# =========================

print("Extracting tags...")

tags = pd.read_csv(RAW_DIR / "tags.csv")

tags_subset = tags[
    tags["movieId"].isin(selected_ids)
].copy()

tags_subset = tags_subset.dropna(subset=["tag"])

tags_subset["tag"] = (
    tags_subset["tag"]
    .str.lower()
    .str.strip()
)

tags_subset = tags_subset[
    tags_subset["tag"] != ""
].drop_duplicates()

tags_subset.to_csv(
    PROCESSED_DIR / "tags_subset.csv",
    index=False
)

# Aggregate tags for each movie
aggregated_tags = (
    tags_subset.groupby("movieId")["tag"]
    .apply(lambda x: " | ".join(sorted(set(x))))
)

movies_subset["tags"] = (
    movies_subset["movieId"]
    .map(aggregated_tags)
    .fillna("")
)

# =========================
# 6. SAVE FIXED SUBSET
# =========================

movies_subset.to_csv(
    PROCESSED_DIR / "movies_subset.csv",
    index=False
)

movies_subset[["movieId"]].to_csv(
    PROCESSED_DIR / "selected_movie_ids.csv",
    index=False
)

# =========================
# 7. VALIDATION
# =========================

print("\n===== FINAL SUBSET =====")
print("Movies:", len(movies_subset))
print("Ratings:", total_ratings)
print("Tags:", len(tags_subset))

print(
    "Movies without tags:",
    (movies_subset["tags"] == "").sum()
)

print("\n===== AVERAGE RATING DISTRIBUTION =====")
print(movies_subset["rating_group"].value_counts())

print("\n===== POPULARITY DISTRIBUTION =====")
print(movies_subset["popularity_group"].value_counts())

print("\n===== RATING COUNT STATISTICS =====")
print(movies_subset["rating_count"].describe())

print("\n===== DISTRIBUTION COMPARISON (%) =====")

for column in ["rating_group", "popularity_group"]:
    comparison = pd.concat(
        [
            movies[column].value_counts(normalize=True) * 100,
            eligible[column].value_counts(normalize=True) * 100,
            movies_subset[column].value_counts(normalize=True) * 100
        ],
        axis=1
    )

    comparison.columns = [
        "Original",
        "Eligible",
        "Subset"
    ]

    print(f"\n{column}:")
    print(comparison.fillna(0).round(2))

print("\nSubset successfully saved!")
