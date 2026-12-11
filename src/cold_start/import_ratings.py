"""Import the prepared ratings into Recombee in batches.

Reads the prepared rating file, validates it, skips ratings already
present in Recombee, and uploads the rest in batches. MovieLens ratings
(0.5-5) are mapped linearly onto Recombee's [-1, 1] scale. Requires a
typed IMPORT confirmation before sending anything.
"""

from pathlib import Path
import os
import time

import pandas as pd
from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import (
    AddRating,
    Batch,
    ListUsers,
    ListUserRatings,
    ListItems
)

ROOT = Path(__file__).resolve().parents[2]
INPUT_FILE = ROOT / "data/final/recombee_ratings.csv"

BATCH_SIZE = 500
BATCH_DELAY = 1
EXPECTED_RATINGS = 80_000

# Connect to Recombee
load_dotenv(ROOT / ".env", override=True)

assert os.environ["RECOMBEE_DB_NAME"] == "upb-univ-prod"
assert os.environ["RECOMBEE_REGION"] == "eu-west"

client = RecombeeClient(
    os.environ["RECOMBEE_DB_NAME"],
    os.environ["RECOMBEE_PRIVATE_TOKEN"],
    region=Region.EU_WEST
)

# Load prepared ratings
ratings = pd.read_csv(
    INPUT_FILE,
    dtype={"userId": str, "movieId": str}
)

# Validate input
assert len(ratings) == EXPECTED_RATINGS
assert ratings["rating"].between(0.5, 5.0).all()
assert not ratings.duplicated(["userId", "movieId"]).any()
assert not ratings[
    ["userId", "movieId", "rating", "timestamp"]
].isna().any().any()

# Verify catalog
existing_items = set(client.send(ListItems()))

missing_items = set(ratings["movieId"]) - existing_items

if missing_items:
    raise RuntimeError(
        f"Missing movies in Recombee: {missing_items}"
    )

# Identify existing ratings
existing_users = set(client.send(ListUsers()))
target_users = set(ratings["userId"])

existing_pairs = set()

print("Checking existing Recombee ratings...", flush=True)

for user in sorted(existing_users & target_users):
    for rating in client.send(ListUserRatings(user)):
        existing_pairs.add((user, rating["itemId"]))

# Prepare pending ratings
pending = [
    row
    for row in ratings.itertuples(index=False)
    if (row.userId, row.movieId) not in existing_pairs
]

total_pending = len(pending)
skipped = len(ratings) - total_pending

print("\nRECOMBEE FULL IMPORT")
print("=" * 50)
print("Database:", os.environ["RECOMBEE_DB_NAME"])
print("Total selected ratings:", len(ratings))
print("Target users:", len(target_users))
print("Existing ratings skipped:", skipped)
print("Pending ratings:", total_pending)
print("Batch size:", BATCH_SIZE)

if total_pending:
    confirmation = input(
        "\nType IMPORT to start: "
    ).strip()

    if confirmation != "IMPORT":
        raise SystemExit("Import cancelled.")

# Import ratings in batches
successful = 0
start_time = time.time()

for start in range(0, total_pending, BATCH_SIZE):

    batch_rows = pending[start:start + BATCH_SIZE]

    requests = [
        AddRating(
            row.userId,
            row.movieId,
            (float(row.rating) - 2.75) / 2.25,
            timestamp=int(row.timestamp),
            cascade_create=True
        )
        for row in batch_rows
    ]

    results = client.send(Batch(requests))

    if len(results) != len(requests):
        raise RuntimeError("Unexpected batch response length.")

    errors = []

    for row, result in zip(batch_rows, results):
        code = int(result["code"])

        if 200 <= code < 300:
            successful += 1
        else:
            errors.append((row.userId, row.movieId, result))

    progress = successful / total_pending * 100
    elapsed = time.time() - start_time

    print(
        f"Imported: {successful:,}/{total_pending:,} "
        f"({progress:.2f}%) | "
        f"Elapsed: {elapsed:.1f}s",
        flush=True
    )

    if errors:
        print("\nBATCH ERRORS")

        for error in errors[:10]:
            print(error)

        raise RuntimeError(
            "Import stopped. Check errors before restarting."
        )

    time.sleep(BATCH_DELAY)

# Import summary
elapsed = time.time() - start_time

print("\nIMPORT SUMMARY")
print("=" * 50)
print("Previously existing:", skipped)
print("New ratings accepted:", successful)
print("Total accounted ratings:", skipped + successful)
print("Elapsed minutes:", round(elapsed / 60, 2))

print("\nIMPORT REQUESTS COMPLETE")
print("Final database verification is still required.")
