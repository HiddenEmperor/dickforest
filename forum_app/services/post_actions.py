from __future__ import annotations

from ..config import MAX_POST_LEN, MAX_TITLE_LEN, WRITE_RATE_LIMIT
from ..repositories import post_repository
from ..uploads import primary_image_path, remove_uploads, serialize_image_paths
from ..utils import append_log, utc_now, valid_category


def create_post(handler, current_user: dict, form: dict[str, str], files: dict[str, dict], remote_ip: str, user_agent: str) -> bool:
    if handler.path != "/posts":
        return False
    if not handler._check_rate_limit("write", WRITE_RATE_LIMIT):
        raise ValueError("发帖过于频繁，请稍后再试")
    category_slug = form.get("category_slug", "general")
    title = form.get("title", "")[:MAX_TITLE_LEN].strip()
    body = form.get("body", "")[:MAX_POST_LEN].strip()
    saved_images = handler._save_images_from_form(form, files, scope="posts")
    if not valid_category(category_slug):
        raise ValueError("分类不合法")
    if not title:
        raise ValueError("标题不能为空")
    if not body and not saved_images:
        raise ValueError("正文和图片至少填写一项")
    with handler._db_conn() as conn:
        post_id = post_repository.create_post(
            conn,
            current_user["id"],
            category_slug,
            title,
            body,
            primary_image_path(saved_images),
            serialize_image_paths(saved_images),
            utc_now(),
            remote_ip,
            user_agent,
        )
        conn.commit()
    append_log("post_create", remote_ip, user_agent, {"user_id": current_user["id"], "post_id": post_id, "category": category_slug})
    handler._redirect_with_flash(f"/posts/{post_id}", notice="主题已发布")
    return True


def handle_post_routes(handler, current_user: dict, form: dict[str, str], files: dict[str, dict], remote_ip: str, user_agent: str) -> bool:
    if not handler.path.startswith("/posts/"):
        return False
    parts = [p for p in handler.path.split("?")[0].split("/") if p]
    if handler.path.endswith("/vote"):
        if not handler._check_rate_limit("write", WRITE_RATE_LIMIT):
            raise ValueError("操作过于频繁，请稍后再试")
        if len(parts) != 3 or not parts[1].isdigit() or form.get("vote") not in {"1", "-1"}:
            raise ValueError("投票参数不合法")
        post_id = int(parts[1])
        handler._set_vote(current_user, "post", post_id, int(form["vote"]))
        append_log("post_vote", remote_ip, user_agent, {"user_id": current_user["id"], "post_id": post_id, "vote": int(form["vote"])})
        if handler._wants_json():
            handler._respond_json(handler._vote_payload(current_user, "post", post_id))
            return True
        handler._redirect(handler._safe_next_path(form.get("next", ""), f"/posts/{post_id}"))
        return True
    if len(parts) == 3 and parts[2] == "edit" and parts[1].isdigit():
        post_id = int(parts[1])
        post = handler._fetch_post(post_id)
        if not post:
            raise ValueError("主题不存在")
        if not handler._can_edit_post(current_user, post):
            handler._reject(403, "没有编辑该主题的权限")
            return True
        category_slug = form.get("category_slug", post["category_slug"])
        title = form.get("title", "")[:MAX_TITLE_LEN].strip()
        body = form.get("body", "")[:MAX_POST_LEN].strip()
        new_images = handler._save_images_from_form(form, files, scope="posts")
        existing_images = post.get("image_paths_list", [post.get("image_path", "")] if post.get("image_path") else [])
        if not valid_category(category_slug):
            raise ValueError("分类不合法")
        final_images = new_images or existing_images
        if not title or (not body and not final_images):
            raise ValueError("正文和图片至少填写一项")
        with handler._db_conn() as conn:
            post_repository.update_post(
                conn,
                post_id,
                category_slug,
                title,
                body,
                primary_image_path(final_images),
                serialize_image_paths(final_images),
                utc_now(),
            )
            conn.commit()
        if new_images:
            remove_uploads(existing_images)
        append_log("post_edit", remote_ip, user_agent, {"user_id": current_user["id"], "post_id": post_id})
        handler._redirect_with_flash(f"/posts/{post_id}", notice="主题已更新")
        return True
    if len(parts) == 3 and parts[2] == "delete" and parts[1].isdigit():
        post_id = int(parts[1])
        post = handler._fetch_post(post_id)
        if not post:
            raise ValueError("主题不存在")
        if not handler._can_delete_post(current_user, post):
            handler._reject(403, "没有删除该主题的权限")
            return True
        comments = handler._fetch_comments(current_user, post_id)
        with handler._db_conn() as conn:
            post_repository.delete_post(conn, post_id)
            conn.commit()
        remove_uploads(post.get("image_paths_list", [post.get("image_path", "")] if post.get("image_path") else []))
        for comment in comments:
            remove_uploads(comment.get("image_paths_list", [comment.get("image_path", "")] if comment.get("image_path") else []))
        append_log("post_delete", remote_ip, user_agent, {"user_id": current_user["id"], "post_id": post_id})
        handler._redirect_with_flash("/", notice="主题已删除")
        return True
    if len(parts) == 3 and parts[2] in {"toggle-pin", "toggle-lock"} and parts[1].isdigit():
        if not handler._can_moderate(current_user):
            handler._reject(403, "没有管理该主题的权限")
            return True
        post_id = int(parts[1])
        post = handler._fetch_post(post_id)
        if not post:
            raise ValueError("主题不存在")
        column = "is_pinned" if parts[2] == "toggle-pin" else "is_locked"
        value = 0 if post[column] else 1
        with handler._db_conn() as conn:
            post_repository.set_post_flag(conn, post_id, column, value, utc_now())
            conn.commit()
        append_log(parts[2], remote_ip, user_agent, {"user_id": current_user["id"], "post_id": post_id, "value": value})
        handler._redirect_with_flash(f"/posts/{post_id}", notice="主题状态已更新")
        return True
    return False
