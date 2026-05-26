from __future__ import annotations

from .database import get_backend


def connect():
    return get_backend().connect()


def init_db() -> None:
    get_backend().init_schema()
