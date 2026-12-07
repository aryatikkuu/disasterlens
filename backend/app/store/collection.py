"""Typed access to one collection, so services work with models instead of dicts."""

from typing import Any, Generic, TypeVar

from pydantic import BaseModel

from .base import DocumentStore

Model = TypeVar("Model", bound=BaseModel)


class NotSaved(LookupError):
    """Raised when something asked for is not saved, or not any more."""


class Collection(Generic[Model]):
    """Saves and loads one kind of model. Every model must have an `id` field."""

    def __init__(self, store: DocumentStore, name: str, model: type[Model]):
        self._store = store
        self._name = name
        self._model = model

    def get(self, doc_id: str) -> Model | None:
        doc = self._store.get(self._name, doc_id)
        return self._model.model_validate(doc) if doc else None

    def require(self, doc_id: str) -> Model:
        item = self.get(doc_id)
        if item is None:
            raise NotSaved("This is no longer saved. Please send it again.")
        return item

    def put(self, item: Model) -> Model:
        self._store.put(self._name, item.id, item.model_dump(mode="json"))
        return item

    def find(self, field: str | None = None, at_least: Any = None) -> list[Model]:
        return [self._model.model_validate(doc) for doc in self._store.find(self._name, field, at_least)]

    def since(self, time_field: str, start: int) -> list[Model]:
        """Items whose `time_field` is at or after `start`, newest first."""
        items = self.find(time_field, start)
        return sorted(items, key=lambda item: getattr(item, time_field), reverse=True)
