"""One shared web client, so every source uses the same timeout, names itself politely, and
has its failures logged."""

import logging
from typing import Any

import httpx

USER_AGENT = "DisasterLens/0.1 (flood warning prototype)"

log = logging.getLogger("uvicorn.error")  # shown in the host's logs beside the server's own lines


class LoggedClient(httpx.Client):
    """Logs why a source failed. It names the server but not the full address, which can hold
    someone's location."""

    def send(self, request: httpx.Request, **kwargs: Any) -> httpx.Response:
        try:
            response = super().send(request, **kwargs)
        except httpx.HTTPError as error:
            log.warning("%s did not answer: %s", request.url.host, type(error).__name__)
            raise
        if response.is_error:
            log.warning("%s answered %s: %s", request.url.host, response.status_code, response.text[:200])
        return response


client = LoggedClient(timeout=30, follow_redirects=True, headers={"User-Agent": USER_AGENT})


def get_json(url: str, **params: Any) -> Any:
    """GET a URL and return its JSON, raising if the server answered with an error."""
    response = client.get(url, params=params)
    response.raise_for_status()
    return response.json()
