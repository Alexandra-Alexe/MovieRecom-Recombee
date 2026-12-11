"""Import the first five movies as a small catalog demonstration."""

import csv
import os
import argparse

from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient
from recombee_api_client.api_requests import Batch, GetItemValues, SetItemValues

from recombee_properties import REGIONS, ROOT

SAMPLE_SIZE = 5
SET_FIELDS = ("genres", "tags", "themes", "tone", "style", "pace", "setting", "audience", "keywords")


def movie_values(row):
    values = {"title": row["title"]}
    year = row["year"].strip()
    if year:
        values["year"] = int(float(year))
    for field in SET_FIELDS:
        values[field] = sorted({value.strip() for value in row[field].split("|") if value.strip()})
    return values


def main():
    parser = argparse.ArgumentParser(description="Import filme în Recombee, în loturi.")
    parser.add_argument("--all", action="store_true", help="Importă întregul catalog de filme.")
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    database = os.getenv("RECOMBEE_DB_NAME")
    token = os.getenv("RECOMBEE_PRIVATE_TOKEN")
    region = os.getenv("RECOMBEE_REGION")
    if database != "upb-univ-prod" or not token or region not in REGIONS:
        raise ValueError("Verifică baza de date, tokenul și regiunea din .env.")
    client = RecombeeClient(database, token, region=REGIONS[region])

    with (ROOT / "data/final/movies_enriched.csv").open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        movies = []
        for row in reader:
            movies.append((row["movieId"], movie_values(row)))
            if not args.all and len(movies) == SAMPLE_SIZE:
                break

    failed = []
    for start in range(0, len(movies), 100):
        batch = movies[start:start + 100]
        response = client.send(Batch([
            SetItemValues(movie_id, values, cascade_create=True)
            for movie_id, values in batch
        ]))
        if len(response) != len(batch):
            raise RuntimeError(f"Răspuns incomplet pentru lotul care începe la {start}.")
        for (movie_id, _), result in zip(batch, response):
            if not 200 <= result.get("code", 0) < 300:
                failed.append((movie_id, result))
        print(f"Procesate {start + len(batch)}/{len(movies)}; erori: {len(failed)}", flush=True)

    if failed:
        for movie_id, result in failed:
            print(f"Eroare film {movie_id}: {result}")
        raise RuntimeError(f"Import incomplet: {len(failed)} filme au eșuat.")
    print("\nVerificare în Recombee:")
    for movie_id, _ in movies[:SAMPLE_SIZE]:
        values = client.send(GetItemValues(movie_id))
        print(f"  {movie_id}: {values.get('title')} | genuri: {values.get('genres')}")


if __name__ == "__main__":
    main()
