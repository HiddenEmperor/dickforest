from __future__ import annotations

from ..repositories import vote_repository
from ..utils import utc_now


def apply_vote_state(handler, current_user: dict | None, items: list[dict], target_type: str) -> None:
    if not items:
        return
    ids = [item["id"] for item in items]
    with handler._db_conn() as conn:
        summary_rows = vote_repository.summarize_votes(conn, target_type, ids)
        current_rows = vote_repository.current_votes_for_user(conn, current_user["id"], target_type, ids) if current_user else []
    summary = {row["target_id"]: row for row in summary_rows}
    current = {row["target_id"]: row["value"] for row in current_rows}
    for item in items:
        row = summary.get(item["id"])
        item["upvotes"] = int(row["upvotes"]) if row and row["upvotes"] is not None else 0
        item["downvotes"] = int(row["downvotes"]) if row and row["downvotes"] is not None else 0
        item["current_vote"] = int(current.get(item["id"], 0))


def set_vote(handler, current_user: dict, target_type: str, target_id: int, value: int) -> None:
    target = handler._fetch_post(target_id) if target_type == "post" else handler._fetch_comment(target_id)
    if not target:
        raise ValueError("目标不存在")
    with handler._db_conn() as conn:
        existing = vote_repository.existing_vote(conn, current_user["id"], target_type, target_id)
        if existing and int(existing["value"]) == value:
            vote_repository.delete_vote(conn, current_user["id"], target_type, target_id)
        else:
            vote_repository.upsert_vote(conn, current_user["id"], target_type, target_id, value, utc_now())
        conn.commit()
