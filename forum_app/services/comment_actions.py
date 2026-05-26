from __future__ import annotations

from ..config import MAX_COMMENT_LEN, WRITE_RATE_LIMIT
from ..repositories import comment_repository
from ..uploads import primary_image_path, remove_uploads, serialize_image_paths
from ..utils import append_log, utc_now


def create_comment(handler, current_user: dict, form: dict[str, str], files: dict[str, dict], remote_ip: str, user_agent: str) -> bool:
    if handler.path != "/comments":
        return False
    if not handler._check_rate_limit("write", WRITE_RATE_LIMIT):
        raise ValueError("回复过于频繁，请稍后再试")
    post_id_raw = form.get("post_id", "")
    body = form.get("body", "")[:MAX_COMMENT_LEN].strip()
    saved_images = handler._save_images_from_form(form, files, scope="comments")
    if not post_id_raw.isdigit():
        raise ValueError("回复内容不合法")
    if not body and not saved_images:
        raise ValueError("回复正文和图片至少填写一项")
    post_id = int(post_id_raw)
    post = handler._fetch_post(post_id)
    if not post:
        raise ValueError("主题不存在")
    if post["is_locked"]:
        raise ValueError("当前主题已锁定")
    with handler._db_conn() as conn:
        comment_repository.create_comment(
            conn,
            post_id,
            current_user["id"],
            body,
            primary_image_path(saved_images),
            serialize_image_paths(saved_images),
            utc_now(),
            remote_ip,
            user_agent,
        )
        conn.commit()
    append_log("comment_create", remote_ip, user_agent, {"user_id": current_user["id"], "post_id": post_id})
    handler._redirect_with_flash(f"/posts/{post_id}", notice="回复已发布")
    return True


def handle_comment_routes(handler, current_user: dict, form: dict[str, str], files: dict[str, dict], remote_ip: str, user_agent: str) -> bool:
    if not handler.path.startswith("/comments/"):
        return False
    parts = [p for p in handler.path.split("?")[0].split("/") if p]
    if handler.path.endswith("/vote"):
        if not handler._check_rate_limit("write", WRITE_RATE_LIMIT):
            raise ValueError("操作过于频繁，请稍后再试")
        if len(parts) != 3 or not parts[1].isdigit() or form.get("vote") not in {"1", "-1"}:
            raise ValueError("投票参数不合法")
        comment_id = int(parts[1])
        comment = handler._fetch_comment(comment_id)
        if not comment:
            raise ValueError("回复不存在")
        handler._set_vote(current_user, "comment", comment_id, int(form["vote"]))
        append_log("comment_vote", remote_ip, user_agent, {"user_id": current_user["id"], "comment_id": comment_id, "vote": int(form["vote"])})
        if handler._wants_json():
            handler._respond_json(handler._vote_payload(current_user, "comment", comment_id))
            return True
        handler._redirect(handler._safe_next_path(form.get("next", ""), f"/posts/{comment['post_id']}"))
        return True
    if len(parts) == 3 and parts[2] == "edit" and parts[1].isdigit():
        comment_id = int(parts[1])
        comment = handler._fetch_comment(comment_id)
        if not comment:
            raise ValueError("回复不存在")
        if not handler._can_edit_comment(current_user, comment):
            handler._reject(403, "没有编辑该回复的权限")
            return True
        post_id_raw = form.get("post_id", "")
        body = form.get("body", "")[:MAX_COMMENT_LEN].strip()
        new_images = handler._save_images_from_form(form, files, scope="comments")
        existing_images = comment.get("image_paths_list", [comment.get("image_path", "")] if comment.get("image_path") else [])
        final_images = new_images or existing_images
        if not post_id_raw.isdigit() or (not body and not final_images):
            raise ValueError("回复正文和图片至少填写一项")
        with handler._db_conn() as conn:
            comment_repository.update_comment(
                conn,
                comment_id,
                body,
                primary_image_path(final_images),
                serialize_image_paths(final_images),
                utc_now(),
            )
            conn.commit()
        if new_images:
            remove_uploads(existing_images)
        append_log("comment_edit", remote_ip, user_agent, {"user_id": current_user["id"], "comment_id": comment_id})
        handler._redirect_with_flash(f"/posts/{int(post_id_raw)}", notice="回复已更新")
        return True
    if len(parts) == 3 and parts[2] == "delete" and parts[1].isdigit():
        comment_id = int(parts[1])
        comment = handler._fetch_comment(comment_id)
        if not comment:
            raise ValueError("回复不存在")
        if not handler._can_delete_comment(current_user, comment):
            handler._reject(403, "没有删除该回复的权限")
            return True
        post_id_raw = form.get("post_id", "")
        if not post_id_raw.isdigit():
            raise ValueError("主题参数不合法")
        with handler._db_conn() as conn:
            comment_repository.delete_comment(conn, comment_id)
            conn.commit()
        remove_uploads(comment.get("image_paths_list", [comment.get("image_path", "")] if comment.get("image_path") else []))
        append_log("comment_delete", remote_ip, user_agent, {"user_id": current_user["id"], "comment_id": comment_id})
        handler._redirect_with_flash(f"/posts/{int(post_id_raw)}", notice="回复已删除")
        return True
    return False
