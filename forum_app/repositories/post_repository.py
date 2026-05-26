from __future__ import annotations

from .common import row_to_dict, rows_to_dicts


def create_post(conn, user_id: int, category_slug: str, title: str, body: str, image_path: str, image_paths: str, created_at: str, remote_ip: str, user_agent: str) -> int:
    cur = conn.execute(
        "INSERT INTO posts (user_id, category_slug, title, body, image_path, image_paths, created_at, updated_at, remote_ip, user_agent) VALUES (?, ?, ?, ?, ?, ?, ?, '', ?, ?)",
        (user_id, category_slug, title, body, image_path, image_paths, created_at, remote_ip, user_agent),
    )
    return int(getattr(cur, "lastrowid", None) or conn.last_insert_id())


def list_posts(conn, category: str, limit: int, offset: int) -> list[dict]:
    where = "WHERE p.category_slug = ?" if category and category != "all" else ""
    args: list = [category] if where else []
    rows = conn.execute(
        f"""SELECT p.id, p.user_id, p.category_slug, p.title, p.body, p.is_pinned, p.is_locked, p.created_at, p.updated_at, p.image_path, p.image_paths, COALESCE(u.nickname, 'Legacy Anonymous') AS author_name, COALESCE(u.role, 'member') AS author_role, (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count FROM posts p LEFT JOIN users u ON u.id = p.user_id {where} ORDER BY p.is_pinned DESC, p.id DESC LIMIT ? OFFSET ?""",
        [*args, limit, offset],
    ).fetchall()
    return rows_to_dicts(rows)


def count_posts(conn, category: str | None = None) -> int:
    if category and category != "all":
        return int(conn.execute("SELECT COUNT(*) FROM posts WHERE category_slug = ?", (category,)).fetchone()[0])
    return int(conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0])


def get_post(conn, post_id: int) -> dict | None:
    row = conn.execute(
        "SELECT p.id, p.user_id, p.category_slug, p.title, p.body, p.is_pinned, p.is_locked, p.created_at, p.updated_at, p.image_path, p.image_paths, COALESCE(u.nickname, 'Legacy Anonymous') AS author_name, COALESCE(u.role, 'member') AS author_role FROM posts p LEFT JOIN users u ON u.id = p.user_id WHERE p.id = ?",
        (post_id,),
    ).fetchone()
    return row_to_dict(row)


def post_exists(conn, post_id: int) -> bool:
    row = conn.execute("SELECT 1 FROM posts WHERE id = ?", (post_id,)).fetchone()
    return bool(row)


def update_post(conn, post_id: int, category_slug: str, title: str, body: str, image_path: str, image_paths: str, updated_at: str) -> None:
    conn.execute(
        "UPDATE posts SET category_slug = ?, title = ?, body = ?, image_path = ?, image_paths = ?, updated_at = ? WHERE id = ?",
        (category_slug, title, body, image_path, image_paths, updated_at, post_id),
    )


def delete_post(conn, post_id: int) -> None:
    conn.execute("DELETE FROM votes WHERE target_type = 'comment' AND target_id IN (SELECT id FROM comments WHERE post_id = ?)", (post_id,))
    conn.execute("DELETE FROM votes WHERE target_type = 'post' AND target_id = ?", (post_id,))
    conn.execute("DELETE FROM comments WHERE post_id = ?", (post_id,))
    conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))


def set_post_flag(conn, post_id: int, column: str, value: int, updated_at: str) -> None:
    conn.execute(f"UPDATE posts SET {column} = ?, updated_at = ? WHERE id = ?", (value, updated_at, post_id))
