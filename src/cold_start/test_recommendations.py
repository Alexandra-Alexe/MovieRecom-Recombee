
from pathlib import Path
import os

from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region

from recommendations import (
    recommend_for_new_user,
    recommend_similar_movies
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

# Test user cold-start
print("\nUSER COLD-START")

result = recommend_for_new_user(
    client, "demo_cold_start_user", count=5
)

assert len(result["recomms"]) == 5

for item in result["recomms"]:
    print(item["values"]["title"])

# Test item cold-start
print("\nITEM COLD-START")

result = recommend_similar_movies(
    client, "124", count=5
)

assert len(result["recomms"]) == 5

for item in result["recomms"]:
    print(item["values"]["title"])

print("\nBOTH FUNCTIONAL TESTS PASSED")
