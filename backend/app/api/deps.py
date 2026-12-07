"""What every route can ask for: the services, and the officer check."""

import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field

from ..container import Container


def services(request: Request) -> Container:
    return request.app.state.container


App = Annotated[Container, Depends(services)]  # a route with an `app: App` argument can use every service


def officer_only(app: App, x_officer_key: str = Header(default="")) -> None:
    """Officer and job routes need the shared officer key, once one is set."""
    key = app.settings.officer_key
    if key and not secrets.compare_digest(x_officer_key, key):
        raise HTTPException(status_code=401, detail="Officer key needed.")


class Point(BaseModel):
    """A point inside Sri Lanka."""

    lat: float = Field(ge=5.5, le=10.2)
    lon: float = Field(ge=79.3, le=82.1)
