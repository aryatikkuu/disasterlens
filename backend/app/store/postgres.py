"""Storage in Postgres, used on Render's free database (or any other Postgres)."""

from typing import Any

from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool


class PostgresStore:
    """Keeps every document as JSON in a single table, like the SQLite store."""

    def __init__(self, url: str):
        # A small pool that replaces broken connections, as hosted databases restart now and then.
        self._pool = ConnectionPool(url, min_size=1, max_size=4, open=True, check=ConnectionPool.check_connection)
        with self._pool.connection() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS docs "
                "(collection TEXT, id TEXT, body JSONB, PRIMARY KEY (collection, id))"
            )

    def get(self, collection: str, doc_id: str) -> dict | None:
        with self._pool.connection() as db:
            row = db.execute(
                "SELECT body FROM docs WHERE collection = %s AND id = %s", (collection, doc_id)
            ).fetchone()
        return row[0] if row else None

    def put(self, collection: str, doc_id: str, doc: dict) -> None:
        with self._pool.connection() as db:
            db.execute(
                "INSERT INTO docs VALUES (%s, %s, %s) "
                "ON CONFLICT (collection, id) DO UPDATE SET body = EXCLUDED.body",
                (collection, doc_id, Jsonb(doc)),
            )

    def find(self, collection: str, field: str | None = None, at_least: Any = None) -> list[dict]:
        with self._pool.connection() as db:
            if field is None:
                rows = db.execute("SELECT body FROM docs WHERE collection = %s", (collection,)).fetchall()
            else:  # JSON values compare like Firestore's: numbers with numbers, text with text
                rows = db.execute(
                    "SELECT body FROM docs WHERE collection = %s AND body -> %s >= %s",
                    (collection, field, Jsonb(at_least)),
                ).fetchall()
        return [row[0] for row in rows]
