from __future__ import annotations

from ..utils import page_url
from ..renderers.pages import (
    render_admin_page,
    render_comment_edit_page,
    render_forum_page,
    render_gate_page,
    render_login_page,
    render_post_form_page,
    render_post_page,
    render_profile_page,
    render_register_page,
)
from . import auth, data_access, permissions


def send_html(handler, body: str, csrf_token: str | None = None, should_set_cookie: bool = False) -> None:
    raw = body.encode("utf-8")
    handler.send_response(200)
    handler._security_headers()
    if getattr(handler, "_clear_flash_cookie_on_response", False):
        auth.clear_flash_cookie(handler)
        handler._clear_flash_cookie_on_response = False
    if should_set_cookie and csrf_token:
        auth.set_csrf_cookie(handler, csrf_token)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(raw)))
    handler.end_headers()
    handler.wfile.write(raw)


def render_login(handler, error: str = "", notice: str = "") -> None:
    token, should_set_cookie = auth.ensure_csrf_token(handler)
    send_html(handler, render_login_page(token, error=error, notice=notice), token, should_set_cookie)


def render_gate(handler, error: str = "", notice: str = "") -> None:
    token, should_set_cookie = auth.ensure_csrf_token(handler)
    send_html(handler, render_gate_page(token, error=error, notice=notice), token, should_set_cookie)


def render_register(handler, error: str = "", notice: str = "") -> None:
    token, should_set_cookie = auth.ensure_csrf_token(handler)
    send_html(handler, render_register_page(token, error=error, notice=notice), token, should_set_cookie)


def render_forum(handler, current_user: dict, category: str, page: int, notice: str = "", error: str = "") -> None:
    posts, total_pages, total_posts = data_access.render_forum_payload(handler, current_user, category, page)
    if page > total_pages:
        handler._redirect(page_url(total_pages, category))
        return
    token, should_set_cookie = auth.ensure_csrf_token(handler)
    body = render_forum_page(current_user, token, posts, data_access.fetch_recent_replies(handler), page, total_pages, total_posts, category or "all", notice=notice, error=error)
    send_html(handler, body, token, should_set_cookie)


def render_post(handler, current_user: dict, post_id: int, notice: str = "", error: str = "") -> None:
    post = data_access.fetch_post(handler, post_id)
    if not post:
        handler._reject(404, "主题不存在")
        return
    post["can_edit"] = permissions.can_edit_post(current_user, post)
    post["can_delete"] = permissions.can_delete_post(current_user, post)
    post["can_manage"] = permissions.can_moderate(current_user)
    token, should_set_cookie = auth.ensure_csrf_token(handler)
    body = render_post_page(current_user, token, post, data_access.fetch_comments(handler, current_user, post_id), notice=notice, error=error)
    send_html(handler, body, token, should_set_cookie)


def render_post_form(handler, current_user: dict, mode: str, action: str, values: dict, notice: str = "", error: str = "") -> None:
    token, should_set_cookie = auth.ensure_csrf_token(handler)
    send_html(handler, render_post_form_page(current_user, token, mode, action, values, notice=notice, error=error), token, should_set_cookie)


def render_comment_form(handler, current_user: dict, comment: dict, post_id: int, notice: str = "", error: str = "") -> None:
    token, should_set_cookie = auth.ensure_csrf_token(handler)
    send_html(handler, render_comment_edit_page(current_user, token, comment, post_id, notice=notice, error=error), token, should_set_cookie)


def render_profile(handler, current_user: dict, notice: str = "", error: str = "") -> None:
    token, should_set_cookie = auth.ensure_csrf_token(handler)
    send_html(handler, render_profile_page(current_user, token, data_access.profile_stats(handler, current_user["id"]), notice=notice, error=error), token, should_set_cookie)


def render_admin(handler, current_user: dict, notice: str = "", error: str = "") -> None:
    token, should_set_cookie = auth.ensure_csrf_token(handler)
    send_html(handler, render_admin_page(current_user, token, data_access.fetch_users(handler), notice=notice, error=error), token, should_set_cookie)


def handle_form_error(handler, path: str, message: str, form: dict[str, str] | None = None) -> None:
    user = handler._current_user()
    form = form or {}
    if path == "/login":
        render_login(handler, error=message)
        return
    if path == "/register":
        render_register(handler, error=message)
        return
    if path == "/gate":
        render_gate(handler, error=message)
        return
    if not user:
        handler._redirect("/gate" if not handler._is_gate_open() else "/login")
        return
    if path == "/profile":
        render_profile(handler, user, error=message)
        return
    if path == "/admin/role" and user["role"] == "admin":
        render_admin(handler, user, error=message)
        return
    if path == "/posts":
        render_forum(handler, user, "all", 1, error=message)
        return
    if path == "/comments":
        post_id_raw = form.get("post_id", "")
        if post_id_raw.isdigit():
            render_post(handler, user, int(post_id_raw), error=message)
            return
        render_forum(handler, user, "all", 1, error=message)
        return
    if path.startswith("/posts/"):
        parts = [p for p in path.split("?")[0].split("/") if p]
        if len(parts) >= 2 and parts[1].isdigit():
            post_id = int(parts[1])
            if len(parts) == 3 and parts[2] == "edit":
                post = handler._fetch_post(post_id)
                if post:
                    render_post_form(handler, user, "edit", f"/posts/{post_id}/edit", post, error=message)
                    return
            render_post(handler, user, post_id, error=message)
            return
    if path.startswith("/comments/"):
        parts = [p for p in path.split("?")[0].split("/") if p]
        if len(parts) >= 2 and parts[1].isdigit():
            comment = handler._fetch_comment(int(parts[1]))
            if comment and len(parts) == 3 and parts[2] == "edit":
                render_comment_form(handler, user, comment, comment["post_id"], error=message)
                return
            if comment:
                render_post(handler, user, comment["post_id"], error=message)
                return
    render_forum(handler, user, "all", 1, error=message)
