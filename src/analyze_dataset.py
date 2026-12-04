
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw" / "ml-32m"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# 1. Load movies
movies = pd.read_csv(RAW_DIR / "movies.csv")
movies = movies.drop_duplicates(subset="movieId")

# 2. Calculate movie statistics in chunks
print("Processing ratings...")

parts = []

for chunk in pd.read_csv(
    RAW_DIR / "ratings.csv",
    usecols=["movieId", "rating"],
    chunksize=1_000_000
):
    chunk = chunk.dropna()
    chunk = chunk[chunk["rating"].between(0.5, 5)]

    stats = chunk.groupby("movieId")["rating"].agg(
        rating_sum="sum",
        rating_count="count"
    )

    parts.append(stats)

movie_stats = pd.concat(parts).groupby(level=0).sum()

movie_stats["avg_rating"] = (
    movie_stats["rating_sum"] / movie_stats["rating_count"]
)

# 3. Merge statistics with movie metadata
movies = movies.merge(
    movie_stats[["avg_rating", "rating_count"]],
    on="movieId",
    how="left"
)

movies["rating_count"] = movies["rating_count"].fillna(0).astype(int)

movies["year"] = pd.to_numeric(
    movies["title"].str.extract(r"\((\d{4})\)\s*$")[0],
    errors="coerce"
)

# 4. Rating categories
movies["rating_group"] = pd.cut(
    movies["avg_rating"],
    bins=[0.5, 1.5, 2.5, 3.5, 4.5, 5.0],
    labels=["Very low", "Low", "Medium", "High", "Very high"],
    include_lowest=True
)

# 5. Popularity categories
movies["popularity_group"] = pd.cut(
    movies["rating_count"],
    bins=[-1, 0, 9, 19, 49, 99, 499, 999, float("inf")],
    labels=[
        "0", "1-9", "10-19", "20-49",
        "50-99", "100-499", "500-999", "1000+"
    ]
)

# 6. Tag availability
tags = pd.read_csv(
    RAW_DIR / "tags.csv",
    usecols=["movieId", "tag"]
).dropna()

tag_counts = tags.groupby("movieId")["tag"].nunique()

movies["tag_count"] = (
    movies["movieId"].map(tag_counts).fillna(0).astype(int)
)

# 7. Dataset analysis
print("\n===== GENERAL STATISTICS =====")
print("Total movies:", len(movies))
print("Movies without ratings:", (movies["rating_count"] == 0).sum())
print("Movies without tags:", (movies["tag_count"] == 0).sum())

print("\n===== AVERAGE RATING DISTRIBUTION =====")
print(movies["rating_group"].value_counts(sort=False))

print("\n===== POPULARITY DISTRIBUTION =====")
print(movies["popularity_group"].value_counts(sort=False))

print("\n===== MINIMUM RATING THRESHOLDS =====")

for threshold in [1, 5, 10, 20, 50, 100]:
    eligible = movies[movies["rating_count"] >= threshold]

    print(f"\nMinimum {threshold} ratings:")
    print("Eligible movies:", len(eligible))
    print(eligible["rating_group"].value_counts(sort=False))

print("\n===== RATING COUNT STATISTICS =====")
print(movies["rating_count"].describe())

print("\n===== GENRE DISTRIBUTION =====")
print(movies["genres"].str.split("|").explode().value_counts())

# 8. Save movie statistics
output_path = PROCESSED_DIR / "movie_statistics.csv"
movies.to_csv(output_path, index=False)

print("\nSaved:", output_path)
