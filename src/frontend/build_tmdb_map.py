"""Build a small movieId -> tmdbId/imdbId map for the 5,000-movie subset.

Reads the full MovieLens links.csv and keeps only the rows for movies in
the project's catalog, producing data/final/movie_links.csv. This small
file powers poster lookups in the frontend without shipping the full
dataset.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
LINKS = ROOT / "data/dataset_full/ml-32m/links.csv"
CATALOG = ROOT / "data/final/movies_enriched.csv"
OUTPUT = ROOT / "data/final/movie_links.csv"


def main():
    catalog_ids = set(
        pd.read_csv(CATALOG, usecols=["movieId"], dtype={"movieId": "Int64"})["movieId"]
    )
    links = pd.read_csv(LINKS, dtype={"movieId": "Int64", "imdbId": str, "tmdbId": "Int64"})
    subset = links[links["movieId"].isin(catalog_ids)].copy()
    subset.to_csv(OUTPUT, index=False)
    print(f"Movies in catalog: {len(catalog_ids)}")
    print(f"Links found:       {len(subset)}")
    print(f"Missing tmdbId:    {subset['tmdbId'].isna().sum()}")
    print(f"Saved to:          {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
