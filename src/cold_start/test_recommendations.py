"""Smoke test for the cold-start recommendation strategies.

Runs both cold-start functions against the live database and checks they
return the requested number of movies. A quick sanity check that the
strategies still work end to end.
"""

from pathlib import Path
import os

from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region

from recommendations import (
    recommend_for_new_user,
    recommend_similar_movies,
)

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env", override=True)

assert os.environ["RECOMBEE_DB_NAME"] == "upb-univ-prod"
assert os.environ["RECOMBEE_REGION"] == "eu-west"

client = RecombeeClient(
    os.environ["RECOMBEE_DB_NAME"],
    os.environ["RECOMBEE_PRIVATE_TOKEN"],
    region=Region.EU_WEST,
)

# Test user cold-start
print("\nUSER COLD-START")

movies = recommend_for_new_user(client, "demo_cold_start_user", count=5)

assert len(movies) == 5

for movie in movies:
    print(movie["title"])

# Test item cold-start
print("\nITEM COLD-START")

movies = recommend_similar_movies(client, "124", count=5)

assert len(movies) == 5

for movie in movies:
    print(movie["title"])

print("\nBOTH FUNCTIONAL TESTS PASSED")
