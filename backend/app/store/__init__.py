"""Storage: one small contract, a local and a cloud implementation."""

from ..config import Settings
from .base import DocumentStore
from .collection import Collection


def make_store(settings: Settings) -> DocumentStore:
    """Pick the database named in the settings."""
    if settings.store == "firestore":
        from .firestore import FirestoreStore  # imported here so laptops need no cloud login

        return FirestoreStore()
    from .sqlite import SqliteStore

    return SqliteStore(settings.sqlite_path)


__all__ = ["Collection", "DocumentStore", "make_store"]
