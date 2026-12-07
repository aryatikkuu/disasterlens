"""Asking public services for data, which sometimes drop the connection."""

import httpx
import pytest

from app.sources.http import SourceClient


def client_that(*answers) -> SourceClient:
    """Answers each request with the next of these, or fails with it."""
    left = list(answers)

    def answer(request: httpx.Request) -> httpx.Response:
        match left.pop(0):
            case Exception() as error:
                raise error
            case status:
                return httpx.Response(status)

    return SourceClient(transport=httpx.MockTransport(answer))


def test_a_dropped_connection_is_tried_once_more():
    reset = httpx.ReadError("Connection reset by peer")
    assert client_that(reset, 200).get("https://example.org").status_code == 200
    with pytest.raises(httpx.ReadError):
        client_that(reset, reset, 200).get("https://example.org")


def test_a_refusal_is_not_tried_again():
    with pytest.raises(httpx.HTTPStatusError):
        client_that(429, 200).get("https://example.org")
