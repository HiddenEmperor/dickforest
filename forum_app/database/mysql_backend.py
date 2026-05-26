from __future__ import annotations

from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from ..config import UPLOAD_DIR
from .base import DatabaseBackend


class MySQLCursorAdapter:
    def __init__(self, cursor) -> None:
        self._cursor = cursor

    def fetchone(self):
        row = self._cursor.fetchone()
        return row

    def fetchall(self):
        return self._cursor.fetchall()

    @property
    def lastrowid(self):
        return self._cursor.lastrowid


class MySQLConnectionAdapter:
    def __init__(self, raw_conn) -> None:
        self._conn = raw_conn

    def execute(self, query: str, params=None):
        cursor = self._conn.cursor()
        cursor.execute(query.replace("?", "%s"), params or ())
        return MySQLCursorAdapter(cursor)

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()

    def last_insert_id(self) -> int:
        return int(self.execute("SELECT LAST_INSERT_ID()").fetchone()["LAST_INSERT_ID()"])

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type:
            self.rollback()
        self.close()


class MySQLBackend(DatabaseBackend):
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    def connect(self):
        try:
            import pymysql
            from pymysql.cursors import DictCursor
        except ImportError as exc:
            raise RuntimeError("MySQL backend requires `pymysql`. Install it before using a mysql DATABASE_URL.") from exc
        parsed = urlparse(self.database_url)
        if parsed.scheme not in {"mysql", "mysql+pymysql"}:
            raise RuntimeError(f"Unsupported MySQL DATABASE_URL: {self.database_url}")
        options = parse_qs(parsed.query)
        conn = pymysql.connect(
            host=parsed.hostname or "127.0.0.1",
            port=parsed.port or 3306,
            user=unquote(parsed.username or ""),
            password=unquote(parsed.password or ""),
            database=(parsed.path or "/").removeprefix("/"),
            charset=options.get("charset", ["utf8mb4"])[0],
            autocommit=False,
            cursorclass=DictCursor,
        )
        return MySQLConnectionAdapter(conn)

    def _index_exists(self, conn: MySQLConnectionAdapter, table_name: str, index_name: str) -> bool:
        row = conn.execute(
            "SELECT 1 FROM information_schema.statistics WHERE table_schema = DATABASE() AND table_name = ? AND index_name = ? LIMIT 1",
            (table_name, index_name),
        ).fetchone()
        return bool(row)

    def _column_exists(self, conn: MySQLConnectionAdapter, table_name: str, column_name: str) -> bool:
        row = conn.execute(
            "SELECT 1 FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = ? AND column_name = ? LIMIT 1",
            (table_name, column_name),
        ).fetchone()
        return bool(row)

    def init_schema(self) -> None:
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id BIGINT PRIMARY KEY AUTO_INCREMENT,
                    username VARCHAR(64) NOT NULL UNIQUE,
                    nickname VARCHAR(128) NOT NULL,
                    password_salt VARCHAR(64) NOT NULL,
                    password_hash VARCHAR(128) NOT NULL,
                    role VARCHAR(32) NOT NULL DEFAULT 'member',
                    bio TEXT NOT NULL,
                    created_at VARCHAR(64) NOT NULL,
                    last_login_at VARCHAR(64) NOT NULL DEFAULT ''
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS posts (
                    id BIGINT PRIMARY KEY AUTO_INCREMENT,
                    user_id BIGINT NULL,
                    category_slug VARCHAR(32) NOT NULL DEFAULT 'general',
                    title VARCHAR(255) NOT NULL,
                    body MEDIUMTEXT NOT NULL,
                    image_path VARCHAR(255) NOT NULL DEFAULT '',
                    image_paths TEXT NOT NULL,
                    is_pinned TINYINT(1) NOT NULL DEFAULT 0,
                    is_locked TINYINT(1) NOT NULL DEFAULT 0,
                    created_at VARCHAR(64) NOT NULL,
                    updated_at VARCHAR(64) NOT NULL DEFAULT '',
                    remote_ip VARCHAR(128) NOT NULL,
                    user_agent TEXT NOT NULL,
                    CONSTRAINT fk_posts_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS comments (
                    id BIGINT PRIMARY KEY AUTO_INCREMENT,
                    post_id BIGINT NOT NULL,
                    user_id BIGINT NULL,
                    body MEDIUMTEXT NOT NULL,
                    image_path VARCHAR(255) NOT NULL DEFAULT '',
                    image_paths TEXT NOT NULL,
                    created_at VARCHAR(64) NOT NULL,
                    updated_at VARCHAR(64) NOT NULL DEFAULT '',
                    remote_ip VARCHAR(128) NOT NULL,
                    user_agent TEXT NOT NULL,
                    CONSTRAINT fk_comments_post FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
                    CONSTRAINT fk_comments_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS votes (
                    id BIGINT PRIMARY KEY AUTO_INCREMENT,
                    user_id BIGINT NOT NULL,
                    target_type VARCHAR(16) NOT NULL,
                    target_id BIGINT NOT NULL,
                    value SMALLINT NOT NULL,
                    created_at VARCHAR(64) NOT NULL,
                    updated_at VARCHAR(64) NOT NULL,
                    UNIQUE KEY uniq_votes_user_target (user_id, target_type, target_id),
                    KEY idx_votes_target (target_type, target_id),
                    CONSTRAINT fk_votes_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
                """
            )
            if not self._column_exists(conn, "posts", "image_paths"):
                conn.execute("ALTER TABLE posts ADD COLUMN image_paths TEXT NOT NULL")
                conn.execute("UPDATE posts SET image_paths = CASE WHEN image_path = '' THEN '[]' ELSE CONCAT('[\"', REPLACE(image_path, '\"', '\\\\\"'), '\"]') END")
            if not self._column_exists(conn, "comments", "image_paths"):
                conn.execute("ALTER TABLE comments ADD COLUMN image_paths TEXT NOT NULL")
                conn.execute("UPDATE comments SET image_paths = CASE WHEN image_path = '' THEN '[]' ELSE CONCAT('[\"', REPLACE(image_path, '\"', '\\\\\"'), '\"]') END")
            if not self._index_exists(conn, "posts", "idx_posts_category_id"):
                conn.execute("CREATE INDEX idx_posts_category_id ON posts(category_slug, id DESC)")
            if not self._index_exists(conn, "comments", "idx_comments_post_id"):
                conn.execute("CREATE INDEX idx_comments_post_id ON comments(post_id, id ASC)")
            if not self._index_exists(conn, "votes", "idx_votes_user_target"):
                conn.execute("CREATE INDEX idx_votes_user_target ON votes(user_id, target_type, target_id)")
            conn.commit()
