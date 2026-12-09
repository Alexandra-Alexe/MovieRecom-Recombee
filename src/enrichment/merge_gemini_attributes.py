
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed"

FIELDS = [
    "themes", "tone", "style", "pace",
    "setting", "audience", "keywords"
]

MODEL = "gemini-2.5-flash"
PROMPT_VERSION = "v1"

# Batch prices per million tokens
INPUT_PRICE = 0.15
OUTPUT_PRICE = 1.25

movies = pd.read_csv(DATA / "movies_subset.csv")
pilot = pd.read_csv(DATA / "gemini_pilot_attributes.csv")

movies["tags"] = movies["tags"].fillna("").str.strip()

movie_lookup = movies.set_index("movieId")

expected_ids = set(movies["movieId"]) - set(pilot["movieId"])

records = []
errors = []
seen_ids = set()


def validate_attributes(attributes):

    if not isinstance(attributes, dict):
        raise ValueError("Invalid JSON object")

    if set(attributes) != set(FIELDS):
        raise ValueError("Invalid categories")

    cleaned = {}

    for field in FIELDS:

        values = attributes[field]

        if not isinstance(values, list):
            raise ValueError(f"Invalid category: {field}")

        if not all(isinstance(v, str) for v in values):
            raise ValueError(f"Invalid values: {field}")

        values = [
            " ".join(v.lower().split())
            for v in values
            if v.strip()
        ]

        cleaned[field] = list(dict.fromkeys(values))[:5]

    return cleaned


with (DATA / "gemini_batch_results.jsonl").open(
    encoding="utf-8"
) as file:

    for line in file:

        if not line.strip():
            continue

        movie_id = None

        try:
            result = json.loads(line)
            movie_id = int(result["key"])

            if movie_id not in expected_ids:
                raise ValueError("Unexpected movie ID")

            if movie_id in seen_ids:
                raise ValueError("Duplicate movie ID")

            seen_ids.add(movie_id)

            if result.get("error"):
                raise ValueError(str(result["error"]))

            response = result["response"]
            candidate = response["candidates"][0]

            if candidate.get("finishReason") != "STOP":
                raise ValueError("Incomplete response")

            parts = candidate["content"]["parts"]

            text = "".join(
                part.get("text", "")
                for part in parts
                if not part.get("thought", False)
            )

            attributes = validate_attributes(
                json.loads(text)
            )

            flattened = list(dict.fromkeys(
                value
                for field in FIELDS
                for value in attributes[field]
            ))

            usage = response.get("usageMetadata", {})

            input_tokens = usage.get("promptTokenCount", 0)
            output_tokens = usage.get("candidatesTokenCount", 0)
            thinking_tokens = usage.get("thoughtsTokenCount", 0)

            cost = (
                input_tokens * INPUT_PRICE
                + (output_tokens + thinking_tokens) * OUTPUT_PRICE
            ) / 1_000_000

            movie = movie_lookup.loc[movie_id]

            record = {
                "movieId": movie_id,
                "title": movie["title"],
                "has_original_tags": bool(movie["tags"]),
                "model": MODEL,
                "prompt_version": PROMPT_VERSION,
            }

            for field in FIELDS:
                record[field] = " | ".join(attributes[field])

            record.update({
                "gemini_attributes": " | ".join(flattened),
                "gemini_json": json.dumps(
                    attributes, ensure_ascii=False
                ),
                "attribute_count": len(flattened),
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "thinking_tokens": thinking_tokens,
                "estimated_cost_usd": cost
            })

            records.append(record)

        except Exception as error:
            errors.append({
                "movieId": movie_id,
                "error": str(error)
            })

# Preserve movies blocked by Gemini safety filters.
# Do not fabricate semantic attributes.

blocked_ids = {625, 203218}

for movie_id in blocked_ids:

    if movie_id not in expected_ids:
        continue

    if any(r["movieId"] == movie_id for r in records):
        continue

    movie = movie_lookup.loc[movie_id]

    record = {
        "movieId": movie_id,
        "title": movie["title"],
        "has_original_tags": bool(movie["tags"]),
        "model": MODEL,
        "prompt_version": PROMPT_VERSION,
        "gemini_attributes": "",
        "gemini_json": json.dumps({
            field: [] for field in FIELDS
        }),
        "attribute_count": 0,
        "input_tokens": {625: 247, 203218: 324}[movie_id],
        "output_tokens": 0,
        "thinking_tokens": 0,
        "enrichment_status": "blocked"
    }

    record["estimated_cost_usd"] = (
        record["input_tokens"] * INPUT_PRICE / 1_000_000
    )

    for field in FIELDS:
        record[field] = ""

    records.append(record)

batch = pd.DataFrame(records)

combined = pd.concat(
    [pilot, batch],
    ignore_index=True
).sort_values("movieId")

missing_ids = set(movies["movieId"]) - set(combined["movieId"])

combined["enrichment_status"] = combined[
    "attribute_count"
].apply(lambda n: "success" if n > 0 else "empty")

combined.loc[
    combined["movieId"].isin(blocked_ids),
    "enrichment_status"
] = "blocked"

unresolved_errors = [
    error for error in errors
    if error["movieId"] not in blocked_ids
]

pd.DataFrame(
    errors, columns=["movieId", "error"]
).to_csv(
    DATA / "gemini_batch_errors.csv", index=False
)

pd.DataFrame({
    "movieId": sorted(missing_ids)
}).to_csv(
    DATA / "gemini_missing_movie_ids.csv", index=False
)

print("=" * 60)
print("GEMINI FINAL VALIDATION")
print("=" * 60)

print(f"Pilot movies: {len(pilot)}")
print(f"Valid batch responses: {len(batch) - len(blocked_ids)}")
print(f"Blocked responses: {len(blocked_ids)}")
print(f"Total processed movies: {len(combined)}")
print(f"Unique movie IDs: {combined['movieId'].nunique()}")
print(f"Duplicate IDs: {combined['movieId'].duplicated().sum()}")
print(f"Missing movies: {len(missing_ids)}")
print(f"Errors: {len(errors)}")

print("\nATTRIBUTE STATISTICS")
print(combined["attribute_count"].describe().round(2))

print("\nEMPTY CATEGORIES")

for field in FIELDS:
    empty = combined[field].fillna("").str.strip().eq("").sum()
    print(f"{field}: {empty}/{len(combined)}")

print("\nTOKEN USAGE")
for column in ["input_tokens", "output_tokens", "thinking_tokens"]:
    print(f"{column}: {combined[column].sum():,}")

print("\nESTIMATED COST")
print(f"Pilot: ${pilot['estimated_cost_usd'].sum():.6f}")

batch_cost = batch.get(
    "estimated_cost_usd", pd.Series(dtype=float)
).sum()

print(f"Batch: ${batch_cost:.6f}")

total_cost = combined["estimated_cost_usd"].sum()

print(f"Total USD: ${total_cost:.6f}")
print(f"Total RON (estimated): {total_cost * 4.95:.2f}")

combined.to_csv(
    DATA / "gemini_movie_attributes.csv",
    index=False
)

if (
    len(combined) != 5000
    or not combined["movieId"].is_unique
    or missing_ids
    or unresolved_errors
):
    print("\nWARNING: Review validation before final merge.")
    raise SystemExit(1)

enriched = movies.merge(
    combined.drop(columns=["title"]),
    on="movieId",
    how="left",
    validate="one_to_one"
)

enriched.to_csv(
    DATA / "movies_enriched.csv",
    index=False
)

print("\nFINAL DATASET")
print(f"Movies: {len(enriched)}")
print(f"Columns: {len(enriched.columns)}")
print(f"Saved to: {DATA / 'movies_enriched.csv'}")

print("\nPROCESS COMPLETE")
