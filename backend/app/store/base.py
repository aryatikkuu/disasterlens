"""The storage contract every database must meet."""

from typing import Any, Protocol


class DocumentStore(Protocol):
    """A tiny document database: named collections of JSON documents, each with an id.

    Kept this small on purpose so a new database only has to implement three methods.
    """

    def get(self, collection: str, doc_id: str) -> dict | None:
        """Return one document, or None if it does not exist."""

    def put(self, collection: str, doc_id: str, doc: dict) -> None:
        """Create or fully replace one document."""

    def find(self, collection: str, field: str | None = None, at_least: Any = None) -> list[dict]:
        """Return every document, or only those whose `field` is >= `at_least`."""
