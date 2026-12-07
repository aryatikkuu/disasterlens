"""Storage: one small contract, with a local, a Postgres and a Firestore implementation."""

from ..config import Settings
from .base import DocumentStore
from .collection import Collection, NotSaved


def make_store(settings: Settings) -> DocumentStore:
    """Pick the database named in the settings."""
    if settings.store == "firestore":
        from .firestore import FirestoreStore  # imported here so laptops need no cloud login

        return FirestoreStore()
    if settings.store == "postgres":
        from .postgres import PostgresStore

        return PostgresStore(settings.database_url)
    from .sqlite import SqliteStore

    return SqliteStore(settings.sqlite_path)


__all__ = ["Collection", "DocumentStore", "NotSaved", "make_store"]
