"""Local storage in one SQLite file, for laptops and tests."""

import json
import sqlite3
import threading
from typing import Any


class SqliteStore:
    """Keeps every document as JSON text in a single table."""

    def __init__(self, path: str):
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()  # the API serves requests from several threads
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS docs "
            "(collection TEXT, id TEXT, body TEXT, PRIMARY KEY (collection, id))"
        )

    def get(self, collection: str, doc_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute(
                "SELECT body FROM docs WHERE collection = ? AND id = ?", (collection, doc_id)
            ).fetchone()
        return json.loads(row[0]) if row else None

    def put(self, collection: str, doc_id: str, doc: dict) -> None:
        with self._lock, self._db:
            self._db.execute(
                "INSERT OR REPLACE INTO docs VALUES (?, ?, ?)", (collection, doc_id, json.dumps(doc))
            )

    def find(self, collection: str, field: str | None = None, at_least: Any = None) -> list[dict]:
        with self._lock:
            rows = self._db.execute(
                "SELECT body FROM docs WHERE collection = ?", (collection,)
            ).fetchall()
        docs = [json.loads(row[0]) for row in rows]
        if field is None:
            return docs
        return [doc for doc in docs if doc.get(field) is not None and doc[field] >= at_least]
