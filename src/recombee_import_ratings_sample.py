"""Import a small, reproducible sample of historical MovieLens ratings."""

import csv
import gzip
import math
import os
from collections import defaultdict

from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient
from recombee_api_client.api_requests import AddRating, Batch, ListUserRatings

from recombee_properties import REGIONS, ROOT

USER_COUNT = 5
MAX_PER_USER = 20


def main():
    load_dotenv(ROOT / ".env")
    database = os.getenv("RECOMBEE_DB_NAME")
    token = os.getenv("RECOMBEE_PRIVATE_TOKEN")
    region = os.getenv("RECOMBEE_REGION")
    if database != "upb-univ-prod" or not token or region not in REGIONS:
        raise ValueError("Verifică baza de date, tokenul și regiunea din .env.")
    client = RecombeeClient(database, token, region=REGIONS[region])

    selected = []
    ratings = defaultdict(list)
    with gzip.open(ROOT / "data/final/ratings_subset.csv.gz", "rt", encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            user = row["userId"]
            if user not in ratings and len(selected) < USER_COUNT:
                selected.append(user)
                ratings[user] = []
            if user in ratings:
                ratings[user].append(row)

    requests = []
    for user in selected:
        history = sorted(ratings[user], key=lambda r: (int(r["timestamp"]), int(r["movieId"])))
        training = history[:math.floor(len(history) * 0.8)][:MAX_PER_USER]
        print(f"Utilizator {user}: {len(history)} ratinguri în fișier, {len(training)} selectate.")
        for row in training:
            # Map MovieLens [0.5, 5] linearly onto Recombee [-1, 1].
            rating = (float(row["rating"]) - 2.75) / 2.25
            requests.append(AddRating(user, row["movieId"], rating,
                                      timestamp=int(row["timestamp"]), cascade_create=True))

    results = client.send(Batch(requests))
    if len(results) != len(requests):
        raise RuntimeError("Răspuns incomplet pentru lotul de ratinguri.")
    failures = [r for r in results if r.get("code") not in (200, 201, 409)]
    print(f"Ratinguri trimise: {len(results)}; erori: {len(failures)}; duplicate existente: "
          f"{sum(r.get('code') == 409 for r in results)}")
    if failures:
        raise RuntimeError(f"Import incomplet: {failures}")
    for user in selected:
        print(f"Recombee: utilizatorul {user} are {len(client.send(ListUserRatings(user)))} ratinguri.")


if __name__ == "__main__":
    main()
