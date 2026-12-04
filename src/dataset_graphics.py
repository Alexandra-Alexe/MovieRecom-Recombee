
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"
FIGURES_DIR = BASE_DIR / "reports" / "figures"

FIGURES_DIR.mkdir(parents=True, exist_ok=True)

movies = pd.read_csv(DATA_DIR / "movie_statistics.csv")
subset = pd.read_csv(DATA_DIR / "movies_subset.csv")

eligible = movies[movies["rating_count"] >= 10].copy()

# Compare distributions
def compare_distribution(column, order, title, filename):
    comparison = pd.DataFrame({
        "Original": movies[column].value_counts(normalize=True),
        "Eligible": eligible[column].value_counts(normalize=True),
        "Subset": subset[column].value_counts(normalize=True)
    }).fillna(0) * 100

    comparison = comparison.reindex(order).fillna(0)

    ax = comparison.plot(
        kind="bar",
        figsize=(11, 6),
        rot=0
    )

    ax.set_title(title)
    ax.set_ylabel("Percentage of movies (%)")
    ax.set_xlabel(column)
    ax.grid(axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / filename, dpi=300)
    plt.close()

# 1. Average rating distribution
compare_distribution(
    "rating_group",
    ["Very low", "Low", "Medium", "High", "Very high"],
    "Average Movie Rating Distribution",
    "average_rating_comparison.png"
)

# 2. Popularity distribution
compare_distribution(
    "popularity_group",
    ["0", "1-9", "10-19", "20-49",
     "50-99", "100-499", "500-999", "1000+"],
    "Movie Popularity Distribution",
    "popularity_comparison.png"
)

# 3. Genre distribution
def genre_distribution(df):
    return (
        df["genres"]
        .fillna("(no genres listed)")
        .str.split("|")
        .explode()
        .value_counts() / len(df) * 100
    )

genres = pd.DataFrame({
    "Original": genre_distribution(movies),
    "Eligible": genre_distribution(eligible),
    "Subset": genre_distribution(subset)
}).fillna(0)

genres = genres.sort_values("Eligible")

genres.plot(kind="barh", figsize=(11, 9))
plt.title("Genre Distribution Comparison")
plt.xlabel("Percentage of movies (%)")
plt.tight_layout()
plt.savefig(FIGURES_DIR / "genre_comparison.png", dpi=300)
plt.close()

# 4. Release decade distribution
for df in [movies, eligible, subset]:
    df["decade"] = (df["year"] // 10) * 10

decades = pd.DataFrame({
    "Original": movies["decade"].value_counts(normalize=True),
    "Eligible": eligible["decade"].value_counts(normalize=True),
    "Subset": subset["decade"].value_counts(normalize=True)
}).fillna(0).sort_index() * 100

decades.index = decades.index.astype(int)

decades.plot(kind="bar", figsize=(13, 6))
plt.title("Release Decade Distribution")
plt.ylabel("Percentage of movies with known year (%)")
plt.tight_layout()
plt.savefig(FIGURES_DIR / "decade_comparison.png", dpi=300)
plt.close()

# 5. Tag availability
with_tags = subset["tags"].fillna("").str.strip().ne("").sum()

plt.figure(figsize=(7, 7))
plt.pie(
    [with_tags, len(subset) - with_tags],
    labels=["With tags", "Without tags"],
    autopct="%1.1f%%",
    startangle=90
)
plt.title("Tag Availability in Selected Movies")
plt.tight_layout()
plt.savefig(FIGURES_DIR / "tag_availability.png", dpi=300)
plt.close()

# 6. User interaction statistics
ratings = pd.read_csv(
    DATA_DIR / "ratings_subset.csv",
    usecols=["userId", "movieId"]
)

user_counts = ratings.groupby("userId")["movieId"].nunique()

plt.figure(figsize=(10, 6))
user_counts.plot(kind="hist", bins=50, log=True)
plt.title("User Activity Distribution")
plt.xlabel("Number of distinct rated movies per user")
plt.ylabel("Number of users (log scale)")
plt.tight_layout()
plt.savefig(FIGURES_DIR / "user_activity.png", dpi=300)
plt.close()

# Final statistics
print("\n===== SUBSET VALIDATION =====")
print("Movies:", len(subset))
print("Unique users:", ratings["userId"].nunique())
print("Ratings:", len(ratings))
print("Movies with tags:", with_tags)
print("Movies without tags:", len(subset) - with_tags)
print("Movies without year:", subset["year"].isna().sum())

print("\nUsers with at least 5 rated movies:",
      (user_counts >= 5).sum())

print("Users with at least 10 rated movies:",
      (user_counts >= 10).sum())

print("\nRatings per user:")
print(user_counts.describe())

print("\nGenre comparison (%):")
print(genres.round(2))

print("\nMaximum genre difference (percentage points):")
print((genres["Eligible"] - genres["Subset"]).abs().max())

print("\nFigures saved to:", FIGURES_DIR)
