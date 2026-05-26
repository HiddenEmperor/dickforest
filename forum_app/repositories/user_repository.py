from __future__ import annotations

from .common import row_to_dict, rows_to_dicts


def username_exists(conn, username: str) -> bool:
    row = conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone()
    return bool(row)


def count_users(conn) -> int:
    return int(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])


def create_user(conn, username: str, nickname: str, salt_hex: str, password_hash: str, role: str, created_at: str) -> int:
    cur = conn.execute(
        "INSERT INTO users (username, nickname, password_salt, password_hash, role, bio, created_at, last_login_at) VALUES (?, ?, ?, ?, ?, '', ?, ?)",
        (username, nickname, salt_hex, password_hash, role, created_at, created_at),
    )
    return int(getattr(cur, "lastrowid", None) or conn.last_insert_id())


def find_user_auth_by_username(conn, username: str) -> dict | None:
    return row_to_dict(conn.execute("SELECT id, password_salt, password_hash FROM users WHERE username = ?", (username,)).fetchone())


def touch_last_login(conn, user_id: int, login_at: str) -> None:
    conn.execute("UPDATE users SET last_login_at = ? WHERE id = ?", (login_at, user_id))


def update_profile(conn, user_id: int, nickname: str, bio: str) -> None:
    conn.execute("UPDATE users SET nickname = ?, bio = ? WHERE id = ?", (nickname, bio, user_id))


def update_role(conn, user_id: int, role: str) -> None:
    conn.execute("UPDATE users SET role = ? WHERE id = ?", (role, user_id))


def list_users(conn) -> list[dict]:
    return rows_to_dicts(conn.execute("SELECT id, username, nickname, role, created_at FROM users ORDER BY id ASC").fetchall())


def user_profile_stats(conn, user_id: int) -> dict:
    return {
        "post_count": int(conn.execute("SELECT COUNT(*) FROM posts WHERE user_id = ?", (user_id,)).fetchone()[0]),
        "comment_count": int(conn.execute("SELECT COUNT(*) FROM comments WHERE user_id = ?", (user_id,)).fetchone()[0]),
    }


def get_user_public_by_id(conn, user_id: int) -> dict | None:
    return row_to_dict(conn.execute("SELECT id, username, nickname, role, bio, created_at FROM users WHERE id = ?", (user_id,)).fetchone())
