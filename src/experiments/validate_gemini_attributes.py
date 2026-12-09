
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

movies = pd.read_csv(
    ROOT / "data/processed/movies_subset.csv"
)

df = pd.read_csv(
    ROOT / "data/processed/gemini_pilot_attributes.csv"
)

FIELDS = [
    "themes",
    "tone",
    "style",
    "pace",
    "setting",
    "audience",
    "keywords"
]

print("=" * 60)
print("SEMANTIC ENRICHMENT VALIDATION")
print("=" * 60)

print(f"\nTotal processed movies: {len(df)}")
print(f"Unique movie IDs: {df['movieId'].nunique()}")
print(f"Duplicate IDs: {df['movieId'].duplicated().sum()}")

unknown_ids = set(df["movieId"]) - set(movies["movieId"])
print(f"Unknown movie IDs: {len(unknown_ids)}")

print("\nATTRIBUTE STATISTICS")
print(df["attribute_count"].describe().round(2))

print("\nEMPTY CATEGORIES")

for field in FIELDS:
    empty = df[field].fillna("").str.strip().eq("").sum()
    print(f"{field}: {empty}/{len(df)}")

print("\nMOVIES WITHOUT ANY GENERATED ATTRIBUTES")
print(df["attribute_count"].eq(0).sum())

print("\nCOMPARISON BY ORIGINAL TAG AVAILABILITY")

summary = df.groupby("has_original_tags").agg(
    movies=("movieId", "count"),
    mean_attributes=("attribute_count", "mean"),
    mean_input_tokens=("input_tokens", "mean"),
    mean_output_tokens=("output_tokens", "mean"),
    mean_cost_usd=("estimated_cost_usd", "mean")
)

print(summary.round(6).to_string())

print("\nJSON STRUCTURE VALIDATION")

invalid_json = 0

for _, row in df.iterrows():
    try:
        attributes = json.loads(row["gemini_json"])

        if set(attributes) != set(FIELDS):
            raise ValueError("Invalid categories")

        for field in FIELDS:
            values = attributes[field]

            if not isinstance(values, list):
                raise ValueError("Invalid list")

            if len(values) > 5:
                raise ValueError("Too many attributes")

            if not all(
                isinstance(value, str) and value.strip()
                for value in values
            ):
                raise ValueError("Invalid attribute")

    except (ValueError, TypeError):
        invalid_json += 1

print(f"Invalid JSON records: {invalid_json}")

print("\nMANUAL INSPECTION — MOVIES WITHOUT ORIGINAL TAGS")

sample = df[df["has_original_tags"] == False]

for _, row in sample.iterrows():
    print("\n" + "-" * 60)
    print(row["title"])

    for field in FIELDS:
        value = row[field] if pd.notna(row[field]) else ""
        print(f"{field}: {value}")

print("\nVALIDATION COMPLETE")
