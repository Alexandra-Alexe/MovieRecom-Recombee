"""Verify that the imported ratings landed in Recombee.

Lists every user's ratings in Recombee (with rate-limit backoff) and
checks them against the prepared rating file: confirms all expected
pairs are present and reports how many movies ended up without any
rating (the cold-start items).
"""

from pathlib import Path
import os
import time

import pandas as pd
from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import (
    Batch,
    ListUsers,
    ListUserRatings
)

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env", override=True)

assert os.environ["RECOMBEE_DB_NAME"] == "upb-univ-prod"

client = RecombeeClient(
    os.environ["RECOMBEE_DB_NAME"],
    os.environ["RECOMBEE_PRIVATE_TOKEN"],
    region=Region.EU_WEST
)

ratings = pd.read_csv(
    ROOT / "data/final/recombee_ratings.csv",
    dtype={"userId": str, "movieId": str}
)

expected_pairs = set(
    zip(ratings["userId"], ratings["movieId"])
)

users = sorted(client.send(ListUsers()))


actual_pairs = set()
BATCH_SIZE = 50
MAX_RETRIES = 5

for start in range(0, len(users), BATCH_SIZE):
    batch_users = users[start:start + BATCH_SIZE]
    pending_users = batch_users.copy()
    retries = 0

    while pending_users:
        results = client.send(
            Batch([
                ListUserRatings(user)
                for user in pending_users
            ])
        )

        assert len(results) == len(pending_users)

        retry_users = []

        for user, result in zip(pending_users, results):
            code = int(result["code"])

            if code == 429:
                retry_users.append(user)
                continue

            if code != 200:
                raise RuntimeError(result)

            for rating in result["json"]:
                actual_pairs.add(
                    (rating["userId"], rating["itemId"])
                )

        pending_users = retry_users

        if pending_users:
            retries += 1

            if retries > MAX_RETRIES:
                raise RuntimeError("Rate limit persists.")

            print(
                "Rate limit reached. Waiting 65 seconds...",
                flush=True
            )

            time.sleep(65)

    print(
        f"Verified users: "
        f"{min(start + BATCH_SIZE, len(users))}/{len(users)}",
        flush=True
    )

    time.sleep(2)

missing = expected_pairs - actual_pairs
confirmed = expected_pairs & actual_pairs

movies = pd.read_csv(
    ROOT / "data/final/movies_enriched.csv",
    dtype={"movieId": str}
)

rated_items = {item for user, item in actual_pairs}

cold_items = movies[
    ~movies["movieId"].isin(rated_items)
]

print("\nFINAL DATABASE VERIFICATION")
print("=" * 50)
print("Total users:", len(users))
print("Expected imported ratings:", len(expected_pairs))
print("Confirmed imported ratings:", len(confirmed))
print("Missing ratings:", len(missing))
print("Total ratings in Recombee:", len(actual_pairs))
print("Movies with ratings:", len(rated_items))
print("Movies without ratings:", len(cold_items))

if missing:
    print("Missing examples:", list(missing)[:10])
else:
    print("\nALL SELECTED RATING PAIRS CONFIRMED")
