"""Cloud storage in Firestore, used when the app runs on Google Cloud, or on another
host that hands it a service account key (the GOOGLE_APPLICATION_CREDENTIALS_JSON setting)."""

import json
import os
from typing import Any

from google.cloud import firestore
from google.oauth2 import service_account
from google.cloud.firestore_v1.base_query import FieldFilter


class FirestoreStore:
    """Maps each collection to a Firestore collection of the same name."""

    def __init__(self):
        self._db = make_client()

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


def make_client() -> firestore.Client:
    """The Firestore client. On Google Cloud, the project and login come from the Cloud
    Run service. On any other host they come from the GOOGLE_APPLICATION_CREDENTIALS_JSON
    setting: a service account's key file, pasted whole."""
    key = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS_JSON", "")
    if key:
        credentials = service_account.Credentials.from_service_account_info(json.loads(key))
        return firestore.Client(project=credentials.project_id, credentials=credentials)
    return firestore.Client()
