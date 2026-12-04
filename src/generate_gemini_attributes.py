import json
import time
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
import os

load_dotenv(override=True)

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY not found. Check your .env file.")

client = genai.Client(api_key=api_key)

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
RAW_DIR = BASE_DIR / "data" / "raw" / "ml-32m"

MOVIES_PATH = PROCESSED_DIR / "movies_subset.csv"
TAGS_PATH = RAW_DIR / "tags.csv"
OUTPUT_PATH = PROCESSED_DIR / "gemini_movie_attributes.csv"

movies = pd.read_csv(MOVIES_PATH)
tags = pd.read_csv(TAGS_PATH)

tags = tags[tags["movieId"].isin(movies["movieId"])].copy()
tags["tag"] = tags["tag"].fillna("").astype(str).str.lower().str.strip()

tags_grouped = (
    tags.groupby("movieId")["tag"]
    .apply(lambda x: ", ".join(list(x)[:30]))
    .reset_index()
    .rename(columns={"tag": "existing_tags"})
)

movies = movies.merge(tags_grouped, on="movieId", how="left")
movies["existing_tags"] = movies["existing_tags"].fillna("")

movies_to_process = movies.head(100).copy()

if OUTPUT_PATH.exists():
    existing = pd.read_csv(OUTPUT_PATH)
    done_ids = set(existing["movieId"])
else:
    existing = pd.DataFrame()
    done_ids = set()

rows = []

def generate_attributes(title, genres, existing_tags):
    prompt = f"""
Generate semantic recommendation attributes for this movie.

Movie title: {title}
Genres: {genres}
Existing user tags: {existing_tags}

Return semantic attributes useful for a movie recommender.
Use short lowercase phrases.
Avoid plot spoilers.
"""

    schema = {
        "type": "object",
        "properties": {
            "themes": {"type": "array", "items": {"type": "string"}},
            "tone": {"type": "array", "items": {"type": "string"}},
            "style": {"type": "array", "items": {"type": "string"}},
            "pace": {"type": "array", "items": {"type": "string"}},
            "setting": {"type": "array", "items": {"type": "string"}},
            "audience": {"type": "array", "items": {"type": "string"}},
            "keywords": {"type": "array", "items": {"type": "string"}},
        },
        "required": [
            "themes",
            "tone",
            "style",
            "pace",
            "setting",
            "audience",
            "keywords",
        ],
    }

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=schema,
            temperature=0.2,
        ),
    )

    return json.loads(response.text)

for idx, row in movies_to_process.iterrows():
    movie_id = row["movieId"]

    if movie_id in done_ids:
        continue

    print(f"Processing {idx + 1}/{len(movies_to_process)}: {row['title']}")

    try:
        attrs = generate_attributes(
            title=row["title"],
            genres=row["genres"],
            existing_tags=row["existing_tags"],
        )

        flat_attributes = []
        for values in attrs.values():
            if isinstance(values, list):
                flat_attributes.extend(values)

        llm_attributes = " ".join(flat_attributes)

        rows.append({
            "movieId": movie_id,
            "title": row["title"],
            "genres": row["genres"],
            "gemini_attributes": llm_attributes,
            "gemini_json": json.dumps(attrs, ensure_ascii=False),
        })

        partial = pd.DataFrame(rows)

        if not existing.empty:
            output = pd.concat([existing, partial], ignore_index=True)
        else:
            output = partial

        output.to_csv(OUTPUT_PATH, index=False)

        time.sleep(1)

    except Exception as e:
            print(f"Error for movieId={movie_id}: {e}")
            print("Waiting 35 seconds because of rate limit...")
            time.sleep(35)
            continue

print(f"Saved to {OUTPUT_PATH}")