from __future__ import annotations


def can_moderate(user: dict) -> bool:
    return user["role"] in {"moderator", "admin"}


def can_edit_post(user: dict, post: dict) -> bool:
    return user["id"] == post["user_id"] or can_moderate(user)


def can_delete_post(user: dict, post: dict) -> bool:
    return can_edit_post(user, post)


def can_edit_comment(user: dict, comment: dict) -> bool:
    return user["id"] == comment["user_id"] or can_moderate(user)


def can_delete_comment(user: dict, comment: dict) -> bool:
    return can_edit_comment(user, comment)
