from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from ..config import DATABASE_URL
from .base import DatabaseBackend
from .mysql_backend import MySQLBackend
from .sqlite_backend import SQLiteBackend


def create_backend(database_url: str) -> DatabaseBackend:
    if database_url.startswith("sqlite:///"):
        return SQLiteBackend(Path(database_url.removeprefix("sqlite:///")))
    if database_url.startswith("mysql://") or database_url.startswith("mysql+pymysql://"):
        return MySQLBackend(database_url)
    raise RuntimeError(f"Unsupported DATABASE_URL: {database_url}")


@lru_cache(maxsize=1)
def get_backend() -> DatabaseBackend:
    return create_backend(DATABASE_URL)
