"""Cloud storage in Firestore, used when the app runs on Google Cloud."""

from typing import Any

from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter


class FirestoreStore:
    """Maps each collection to a Firestore collection of the same name."""

    def __init__(self):
        self._db = firestore.Client()  # project and login come from the Cloud Run service

    def get(self, collection: str, doc_id: str) -> dict | None:
        snapshot = self._db.collection(collection).document(doc_id).get()
        return snapshot.to_dict() if snapshot.exists else None

    def put(self, collection: str, doc_id: str, doc: dict) -> None:
        self._db.collection(collection).document(doc_id).set(doc)

    def find(self, collection: str, field: str | None = None, at_least: Any = None) -> list[dict]:
        query = self._db.collection(collection)
        if field is not None:
            query = query.where(filter=FieldFilter(field, ">=", at_least))
        return [snapshot.to_dict() for snapshot in query.stream()]
