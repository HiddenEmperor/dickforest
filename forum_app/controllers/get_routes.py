from __future__ import annotations

import mimetypes
from urllib.parse import parse_qs, unquote, urlparse

from ..config import READ_RATE_LIMIT
from ..uploads import UPLOAD_DIR
from ..utils import query_int, valid_category


def _resolve_messages(handler, params: dict[str, list[str]]) -> tuple[str, str]:
    flash_notice, flash_error = handler._consume_flash()
    return (
        flash_notice or params.get("notice", [""])[0],
        flash_error or params.get("error", [""])[0],
    )


def handle_get(handler) -> None:
    if not handler._is_allowed():
        handler._reject(403, "Access is limited to the approved network.")
        return
    if not handler._check_rate_limit("read", READ_RATE_LIMIT):
        handler._reject(429, "请求过于频繁，请稍后再试")
        return
    parsed = urlparse(handler.path)
    params = parse_qs(parsed.query)
    notice, error = _resolve_messages(handler, params)
    if parsed.path == "/health":
        body = b"OK"
        handler.send_response(200)
        handler._security_headers()
        handler.send_header("Content-Type", "text/plain; charset=utf-8")
        handler.send_header("Content-Length", str(len(body)))
        handler.end_headers()
        handler.wfile.write(body)
        return
    if parsed.path.startswith("/uploads/"):
        name = unquote(parsed.path.removeprefix("/uploads/").strip("/"))
        target = (UPLOAD_DIR / name).resolve()
        if not target.is_relative_to(UPLOAD_DIR.resolve()) or not target.is_file():
            handler._reject(404, "图片不存在")
            return
        data = target.read_bytes()
        handler.send_response(200)
        handler._security_headers()
        handler.send_header("Content-Type", mimetypes.guess_type(str(target))[0] or "application/octet-stream")
        handler.send_header("Content-Length", str(len(data)))
        handler.end_headers()
        handler.wfile.write(data)
        return
    if parsed.path == "/login":
        if not handler._is_gate_open():
            handler._redirect("/gate")
            return
        handler._render_login(error=error, notice=notice)
        return
    if parsed.path == "/register":
        if not handler._is_gate_open():
            handler._redirect("/gate")
            return
        handler._render_register(error=error, notice=notice)
        return
    if parsed.path == "/gate":
        handler._render_gate(error=error, notice=notice)
        return
    if parsed.path == "/logout":
        handler.send_response(303)
        handler._security_headers()
        handler._clear_session_cookie()
        handler._clear_gate_cookie()
        handler.send_header("Location", "/gate")
        handler.end_headers()
        return

    user = handler._current_user()
    if parsed.path == "/":
        if not handler._is_gate_open():
            handler._redirect("/gate")
            return
        if not user:
            handler._redirect("/login")
            return
        category = params.get("category", ["all"])[0]
        category = category if category == "all" or valid_category(category) else "all"
        handler._render_forum(user, category, query_int(params, "page", 1), notice=notice, error=error)
        return
    if parsed.path == "/profile":
        if not handler._is_gate_open():
            handler._redirect("/gate")
            return
        if not user:
            handler._redirect("/login")
            return
        handler._render_profile(user, notice=notice, error=error)
        return
    if parsed.path == "/admin":
        if not handler._is_gate_open():
            handler._redirect("/gate")
            return
        if not user:
            handler._redirect("/login")
            return
        if user["role"] != "admin":
            handler._reject(403, "管理员权限不足")
            return
        handler._render_admin(user, notice=notice, error=error)
        return
    if parsed.path.startswith("/posts/"):
        if not handler._is_gate_open():
            handler._redirect("/gate")
            return
        if not user:
            handler._redirect("/login")
            return
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) == 2 and parts[1].isdigit():
            handler._render_post(user, int(parts[1]), notice=notice, error=error)
            return
        if len(parts) == 3 and parts[1].isdigit() and parts[2] == "edit":
            post = handler._fetch_post(int(parts[1]))
            if not post:
                handler._reject(404, "主题不存在")
                return
            if not handler._can_edit_post(user, post):
                handler._reject(403, "没有编辑该主题的权限")
                return
            handler._render_post_form(user, "edit", f"/posts/{post['id']}/edit", post, notice=notice, error=error)
            return
    if parsed.path.startswith("/comments/"):
        if not handler._is_gate_open():
            handler._redirect("/gate")
            return
        if not user:
            handler._redirect("/login")
            return
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) == 3 and parts[1].isdigit() and parts[2] == "edit":
            comment = handler._fetch_comment(int(parts[1]))
            post_id = query_int(params, "post_id", 0)
            if not comment or not post_id:
                handler._reject(404, "回复不存在")
                return
            if not handler._can_edit_comment(user, comment):
                handler._reject(403, "没有编辑该回复的权限")
                return
            handler._render_comment_form(user, comment, post_id, notice=notice, error=error)
            return
    handler._reject(404, "Not found")


def handle_head(handler) -> None:
    if not handler._is_allowed():
        handler.send_response(403)
        handler._security_headers()
        handler.end_headers()
        return
    parsed = urlparse(handler.path)
    if parsed.path == "/health":
        handler.send_response(200)
        handler._security_headers()
        handler.send_header("Content-Type", "text/plain; charset=utf-8")
        handler.send_header("Content-Length", "2")
        handler.end_headers()
        return
    if parsed.path in {"/", "/login", "/register", "/profile", "/admin", "/gate"}:
        handler.send_response(200)
        handler._security_headers()
        handler.end_headers()
        return
    handler.send_response(404)
    handler._security_headers()
    handler.end_headers()
