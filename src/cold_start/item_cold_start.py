"""Demo: item cold-start recommendations for a source movie.

Prints a source movie's attributes and the content-based similar movies
returned for it, driven purely by item properties including the LLM
attributes. Works even for movies without any ratings. Standalone check
of the item cold-start behavior, independent of the frontend.
"""

from pathlib import Path
import os

from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import (
    GetItemValues,
    RecommendItemsToItem
)

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env", override=True)

assert os.environ["RECOMBEE_DB_NAME"] == "upb-univ-prod"
assert os.environ["RECOMBEE_REGION"] == "eu-west"

client = RecombeeClient(
    os.environ["RECOMBEE_DB_NAME"],
    os.environ["RECOMBEE_PRIVATE_TOKEN"],
    region=Region.EU_WEST
)

ITEM_ID = "124"

# Retrieve source movie
movie = client.send(GetItemValues(ITEM_ID))

print("\nSOURCE MOVIE")
print("Title:", movie["title"])
print("Genres:", movie["genres"])
print("Tags:", movie["tags"])
print("Themes:", movie["themes"])
print("Tone:", movie["tone"])

# Content-based recommendations
result = client.send(
    RecommendItemsToItem(
        ITEM_ID,
        None,
        10,
        logic="recombee:similar-properties",
        return_properties=True,
        included_properties=[
            "title",
            "genres",
            "themes",
            "tone"
        ]
    )
)

print("\nITEM COLD-START RECOMMENDATIONS")

for position, item in enumerate(result["recomms"], 1):
    values = item["values"]

    print(f"\n{position}. {values['title']}")
    print("Genres:", values["genres"])
    print("Themes:", values["themes"])
    print("Tone:", values["tone"])
