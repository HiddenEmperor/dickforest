from __future__ import annotations

import sqlite3
from pathlib import Path

from ..config import UPLOAD_DIR
from ..utils import ensure_column
from .base import DatabaseBackend


class SQLiteBackend(DatabaseBackend):
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON")
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT NOT NULL UNIQUE,
                    nickname TEXT NOT NULL,
                    password_salt TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'member',
                    bio TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    last_login_at TEXT NOT NULL DEFAULT ''
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS posts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    category_slug TEXT NOT NULL DEFAULT 'general',
                    title TEXT NOT NULL,
                    body TEXT NOT NULL,
                    image_path TEXT NOT NULL DEFAULT '',
                    image_paths TEXT NOT NULL DEFAULT '[]',
                    is_pinned INTEGER NOT NULL DEFAULT 0,
                    is_locked INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT '',
                    remote_ip TEXT NOT NULL,
                    user_agent TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS comments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    post_id INTEGER NOT NULL,
                    user_id INTEGER,
                    body TEXT NOT NULL,
                    image_path TEXT NOT NULL DEFAULT '',
                    image_paths TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT '',
                    remote_ip TEXT NOT NULL,
                    user_agent TEXT NOT NULL,
                    FOREIGN KEY(post_id) REFERENCES posts(id) ON DELETE CASCADE,
                    FOREIGN KEY(user_id) REFERENCES users(id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS votes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    target_type TEXT NOT NULL,
                    target_id INTEGER NOT NULL,
                    value INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    UNIQUE(user_id, target_type, target_id),
                    CHECK (target_type IN ('post', 'comment')),
                    CHECK (value IN (-1, 1)),
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                )
                """
            )
            ensure_column(conn, "posts", "user_id", "INTEGER")
            ensure_column(conn, "posts", "category_slug", "TEXT NOT NULL DEFAULT 'general'")
            ensure_column(conn, "posts", "is_pinned", "INTEGER NOT NULL DEFAULT 0")
            ensure_column(conn, "posts", "is_locked", "INTEGER NOT NULL DEFAULT 0")
            ensure_column(conn, "posts", "updated_at", "TEXT NOT NULL DEFAULT ''")
            ensure_column(conn, "posts", "image_path", "TEXT NOT NULL DEFAULT ''")
            ensure_column(conn, "posts", "image_paths", "TEXT NOT NULL DEFAULT '[]'")
            ensure_column(conn, "comments", "user_id", "INTEGER")
            ensure_column(conn, "comments", "updated_at", "TEXT NOT NULL DEFAULT ''")
            ensure_column(conn, "comments", "image_path", "TEXT NOT NULL DEFAULT ''")
            ensure_column(conn, "comments", "image_paths", "TEXT NOT NULL DEFAULT '[]'")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_posts_category_id ON posts(category_slug, id DESC)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_comments_post_id ON comments(post_id, id ASC)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_votes_target ON votes(target_type, target_id)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_votes_user_target ON votes(user_id, target_type, target_id)")
            conn.commit()
