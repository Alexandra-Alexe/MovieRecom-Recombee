"""Define movie properties in the project's Recombee database."""

import os
from pathlib import Path

from dotenv import load_dotenv
from recombee_api_client.api_client import RecombeeClient, Region
from recombee_api_client.api_requests import AddItemProperty, ListItemProperties

ROOT = Path(__file__).resolve().parents[1]
PROPERTIES = {
    "title": "string",
    "year": "int",
    "genres": "set",
    "tags": "set",
    "themes": "set",
    "tone": "set",
    "style": "set",
    "pace": "set",
    "setting": "set",
    "audience": "set",
    "keywords": "set",
}
REGIONS = {
    "eu-west": Region.EU_WEST,
    "us-west": Region.US_WEST,
    "ca-east": Region.CA_EAST,
    "ap-se": Region.AP_SE,
}


def main():
    load_dotenv(ROOT / ".env")
    database = os.getenv("RECOMBEE_DB_NAME")
    token = os.getenv("RECOMBEE_PRIVATE_TOKEN")
    region = os.getenv("RECOMBEE_REGION")
    if database != "upb-univ-prod" or not token or region not in REGIONS:
        raise ValueError("Verifică baza de date, tokenul și regiunea din .env.")

    client = RecombeeClient(database, token, region=REGIONS[region])
    existing = {p["name"]: p["type"] for p in client.send(ListItemProperties())}
    for name, kind in PROPERTIES.items():
        if name in existing:
            if existing[name] != kind:
                raise ValueError(f"Proprietatea {name} are alt tip: {existing[name]}.")
            print(f"Există deja: {name} ({kind})")
            continue
        client.send(AddItemProperty(name, kind))
        print(f"Creată: {name} ({kind})")

    print("\nProprietăți în Recombee:")
    for prop in client.send(ListItemProperties()):
        print(f"  {prop['name']}: {prop['type']}")


if __name__ == "__main__":
    main()
