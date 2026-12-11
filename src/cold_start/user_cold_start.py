"""Demo: user cold-start recommendations for a brand-new user.

Requests recommendations for a user with no interaction history and
prints the resulting popular, highly rated movies. Standalone check of
the user cold-start behavior, independent of the frontend.
"""

from pathlib import Path
import os

from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import RecommendItemsToUser

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env", override=True)

assert os.environ["RECOMBEE_DB_NAME"] == "upb-univ-prod"
assert os.environ["RECOMBEE_REGION"] == "eu-west"

client = RecombeeClient(
    os.environ["RECOMBEE_DB_NAME"],
    os.environ["RECOMBEE_PRIVATE_TOKEN"],
    region=Region.EU_WEST
)

USER_ID = "demo_cold_start_user"

result = client.send(
    RecommendItemsToUser(
        USER_ID,
        10,
        cascade_create=True,
        logic="recombee:custom-sort",
        booster="'weighted_rating'",
        return_properties=True,
        included_properties=[
            "title",
            "avg_rating",
            "rating_count",
            "weighted_rating"
        ]
    )
)

print("\nUSER COLD-START RECOMMENDATIONS\n")

for position, item in enumerate(result["recomms"], 1):
    values = item["values"]

    print(
        f"{position}. {values['title']} | "
        f"Rating: {values['avg_rating']:.3f} | "
        f"Votes: {values['rating_count']} | "
        f"Score: {values['weighted_rating']:.4f}"
    )
