from __future__ import annotations

from ..config import POSTS_PER_PAGE
from ..repositories import comment_repository, post_repository, user_repository
from ..uploads import parse_image_paths
from . import permissions, voting


def _with_image_list(item: dict) -> dict:
    image_paths = parse_image_paths(item.get("image_paths", ""), item.get("image_path", ""))
    item["image_paths_list"] = image_paths
    item["image_path"] = image_paths[0] if image_paths else ""
    return item


def forum_listing(handler, current_user: dict, category: str, page: int) -> tuple[list[dict], int]:
    offset = (page - 1) * POSTS_PER_PAGE
    with handler._db_conn() as conn:
        total = post_repository.count_posts(conn, category)
        rows = post_repository.list_posts(conn, category, POSTS_PER_PAGE, offset)
    posts = []
    for row in rows:
        post = _with_image_list(dict(row))
        post["body_preview"] = (post["body"][:220] + "...") if len(post["body"]) > 220 else post["body"]
        post["can_edit"] = permissions.can_edit_post(current_user, post)
        post["can_delete"] = permissions.can_delete_post(current_user, post)
        post["can_manage"] = permissions.can_moderate(current_user)
        posts.append(post)
    voting.apply_vote_state(handler, current_user, posts, "post")
    return posts, max(1, (total + POSTS_PER_PAGE - 1) // POSTS_PER_PAGE)


def fetch_recent_replies(handler, limit: int = 5) -> list[dict]:
    with handler._db_conn() as conn:
        replies = comment_repository.list_recent_replies(conn, limit)
    return [_with_image_list(dict(reply)) for reply in replies]


def fetch_post(handler, post_id: int) -> dict | None:
    with handler._db_conn() as conn:
        post = post_repository.get_post(conn, post_id)
    if post:
        post = _with_image_list(post)
        voting.apply_vote_state(handler, handler._current_user(), [post], "post")
    return post


def fetch_comments(handler, current_user: dict, post_id: int) -> list[dict]:
    with handler._db_conn() as conn:
        rows = comment_repository.list_comments_by_post(conn, post_id)
    comments = []
    for row in rows:
        comment = _with_image_list(dict(row))
        comment["can_edit"] = permissions.can_edit_comment(current_user, comment)
        comment["can_delete"] = permissions.can_delete_comment(current_user, comment)
        comments.append(comment)
    voting.apply_vote_state(handler, current_user, comments, "comment")
    return comments


def profile_stats(handler, user_id: int) -> dict:
    with handler._db_conn() as conn:
        return user_repository.user_profile_stats(conn, user_id)


def fetch_users(handler) -> list[dict]:
    with handler._db_conn() as conn:
        return user_repository.list_users(conn)


def fetch_comment(handler, comment_id: int) -> dict | None:
    with handler._db_conn() as conn:
        comment = comment_repository.get_comment(conn, comment_id)
    if comment:
        comment = _with_image_list(comment)
        voting.apply_vote_state(handler, handler._current_user(), [comment], "comment")
    return comment


def render_forum_payload(handler, current_user: dict, category: str, page: int) -> tuple[list[dict], int, int]:
    posts, total_pages = forum_listing(handler, current_user, category, page)
    with handler._db_conn() as conn:
        total_posts = post_repository.count_posts(conn, category)
    return posts, total_pages, total_posts
