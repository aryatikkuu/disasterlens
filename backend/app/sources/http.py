"""One shared web client, so every source uses the same timeout and names itself politely."""

from typing import Any

import httpx

USER_AGENT = "DisasterLens/0.1 (flood warning prototype)"

client = httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": USER_AGENT})


def get_json(url: str, **params: Any) -> Any:
    """GET a URL and return its JSON, raising if the server answered with an error."""
    response = client.get(url, params=params)
    response.raise_for_status()
    return response.json()
