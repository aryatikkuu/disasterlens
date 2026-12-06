"""Lists of places from OpenStreetMap's public Overpass servers. They are often too busy to ask
while the app runs, so this is only used to make the saved lists in app/data."""

import httpx

from .http import client

SERVERS = (
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
)
IN_SRI_LANKA = '[out:json][timeout:170];area["ISO3166-1"="LK"][admin_level=2]->.lk;'  # start a query with this


def ask(query: str) -> list[dict]:
    """Ask each server in turn until one answers."""
    for server in SERVERS:
        try:
            response = client.post(server, data={"data": query}, timeout=180)
            response.raise_for_status()
            return response.json()["elements"]
        except (httpx.HTTPError, ValueError, KeyError):
            continue  # busy or broken server: try the next one
    raise RuntimeError("No Overpass server answered. Try again in a few minutes.")
