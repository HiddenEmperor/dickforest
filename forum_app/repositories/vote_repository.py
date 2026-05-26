from __future__ import annotations

from .common import row_to_dict, rows_to_dicts


def summarize_votes(conn, target_type: str, ids: list[int]) -> list[dict]:
    if not ids:
        return []
    placeholders = ",".join("?" for _ in ids)
    rows = conn.execute(
        f"SELECT target_id, SUM(CASE WHEN value = 1 THEN 1 ELSE 0 END) AS upvotes, SUM(CASE WHEN value = -1 THEN 1 ELSE 0 END) AS downvotes FROM votes WHERE target_type = ? AND target_id IN ({placeholders}) GROUP BY target_id",
        [target_type, *ids],
    ).fetchall()
    return rows_to_dicts(rows)


def current_votes_for_user(conn, user_id: int, target_type: str, ids: list[int]) -> list[dict]:
    if not ids:
        return []
    placeholders = ",".join("?" for _ in ids)
    rows = conn.execute(
        f"SELECT target_id, value FROM votes WHERE user_id = ? AND target_type = ? AND target_id IN ({placeholders})",
        [user_id, target_type, *ids],
    ).fetchall()
    return rows_to_dicts(rows)


def existing_vote(conn, user_id: int, target_type: str, target_id: int):
    return row_to_dict(
        conn.execute(
            "SELECT value FROM votes WHERE user_id = ? AND target_type = ? AND target_id = ?",
            (user_id, target_type, target_id),
        ).fetchone()
    )


def delete_vote(conn, user_id: int, target_type: str, target_id: int) -> None:
    conn.execute("DELETE FROM votes WHERE user_id = ? AND target_type = ? AND target_id = ?", (user_id, target_type, target_id))


def upsert_vote(conn, user_id: int, target_type: str, target_id: int, value: int, now: str) -> None:
    existing = existing_vote(conn, user_id, target_type, target_id)
    if existing:
        conn.execute(
            "UPDATE votes SET value = ?, updated_at = ? WHERE user_id = ? AND target_type = ? AND target_id = ?",
            (value, now, user_id, target_type, target_id),
        )
        return
    conn.execute(
        "INSERT INTO votes (user_id, target_type, target_id, value, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
        (user_id, target_type, target_id, value, now, now),
    )
