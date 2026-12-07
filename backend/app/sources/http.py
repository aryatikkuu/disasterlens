"""One shared web client, so every source uses the same timeout, names itself politely, and
has its failures logged and raised."""

import logging
from typing import Any

import httpx

USER_AGENT = "DisasterLens/0.1 (flood warning prototype)"
DROPPED = (httpx.NetworkError, httpx.RemoteProtocolError)

log = logging.getLogger("uvicorn.error")  # shown in the host's logs beside the server's own lines


class SourceClient(httpx.Client):
    """Asks once more if the connection drops. Raises an httpx.HTTPError when a source fails, and logs why. The
    log names the server but not the full address, which can hold someone's location."""

    def send(self, request: httpx.Request, **kwargs: Any) -> httpx.Response:
        try:
            try:
                answer = super().send(request, **kwargs)
            except DROPPED:
                answer = super().send(request, **kwargs)
            return answer.raise_for_status()
        except httpx.HTTPStatusError as error:
            answer = error.response
            log.warning("%s answered %s: %s", request.url.host, answer.status_code, answer.text[:200])
            raise
        except httpx.HTTPError as error:
            log.warning("%s did not answer: %s", request.url.host, type(error).__name__)
            raise


client = SourceClient(timeout=30, follow_redirects=True, headers={"User-Agent": USER_AGENT})


def get_json(url: str, **params: Any) -> Any:
    return client.get(url, params=params).json()
