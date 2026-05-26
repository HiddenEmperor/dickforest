from __future__ import annotations

from .common import row_to_dict, rows_to_dicts


def create_comment(conn, post_id: int, user_id: int, body: str, image_path: str, image_paths: str, created_at: str, remote_ip: str, user_agent: str) -> int:
    cur = conn.execute(
        "INSERT INTO comments (post_id, user_id, body, image_path, image_paths, created_at, updated_at, remote_ip, user_agent) VALUES (?, ?, ?, ?, ?, ?, '', ?, ?)",
        (post_id, user_id, body, image_path, image_paths, created_at, remote_ip, user_agent),
    )
    return int(getattr(cur, "lastrowid", None) or conn.last_insert_id())


def list_comments_by_post(conn, post_id: int) -> list[dict]:
    return rows_to_dicts(
        conn.execute(
            "SELECT c.id, c.post_id, c.user_id, c.body, c.created_at, c.updated_at, c.image_path, c.image_paths, COALESCE(u.nickname, 'Legacy Anonymous') AS author_name, COALESCE(u.role, 'member') AS author_role FROM comments c LEFT JOIN users u ON u.id = c.user_id WHERE c.post_id = ? ORDER BY c.id ASC",
            (post_id,),
        ).fetchall()
    )


def list_recent_replies(conn, limit: int = 5) -> list[dict]:
    return rows_to_dicts(
        conn.execute(
            "SELECT c.id, c.post_id, c.body, c.image_path, c.image_paths, c.created_at, p.title AS post_title, COALESCE(u.nickname, 'Legacy Anonymous') AS author_name FROM comments c JOIN posts p ON p.id = c.post_id LEFT JOIN users u ON u.id = c.user_id ORDER BY c.id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    )


def get_comment(conn, comment_id: int) -> dict | None:
    return row_to_dict(conn.execute("SELECT id, post_id, user_id, body, image_path, image_paths, created_at, updated_at FROM comments WHERE id = ?", (comment_id,)).fetchone())


def comment_exists(conn, comment_id: int) -> bool:
    row = conn.execute("SELECT 1 FROM comments WHERE id = ?", (comment_id,)).fetchone()
    return bool(row)


def update_comment(conn, comment_id: int, body: str, image_path: str, image_paths: str, updated_at: str) -> None:
    conn.execute("UPDATE comments SET body = ?, image_path = ?, image_paths = ?, updated_at = ? WHERE id = ?", (body, image_path, image_paths, updated_at, comment_id))


def delete_comment(conn, comment_id: int) -> None:
    conn.execute("DELETE FROM votes WHERE target_type = 'comment' AND target_id = ?", (comment_id,))
    conn.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
