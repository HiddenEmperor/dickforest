from __future__ import annotations

import hashlib
import hmac

from ..config import AUTH_RATE_LIMIT, GATE_PASSWORD_SHA256, GATE_SECRET, MAX_NICKNAME_LEN, MAX_USERNAME_LEN
from ..repositories import user_repository
from ..utils import append_log, hash_password, utc_now, verify_password


def submit_gate(handler, form: dict[str, str], remote_ip: str, user_agent: str) -> bool:
    if handler.path != "/gate":
        return False
    if not handler._check_rate_limit("auth", AUTH_RATE_LIMIT):
        raise ValueError("访问密钥验证过于频繁，请稍后再试")
    password = form.get("password", "")
    if not GATE_PASSWORD_SHA256 or not GATE_SECRET:
        raise ValueError("站点访问密钥尚未配置")
    if not hmac.compare_digest(hashlib.sha256(password.encode("utf-8")).hexdigest(), GATE_PASSWORD_SHA256):
        append_log("gate_failed", remote_ip, user_agent, {})
        handler._render_gate(error="访问密钥错误")
        return True
    append_log("gate_ok", remote_ip, user_agent, {})
    handler.send_response(303)
    handler._security_headers()
    handler._set_gate_cookie()
    handler.send_header("Location", "/login")
    handler.end_headers()
    return True


def register(handler, form: dict[str, str], remote_ip: str, user_agent: str) -> bool:
    if handler.path != "/register":
        return False
    if not handler._is_gate_open():
        handler._redirect("/gate")
        return True
    if not handler._check_rate_limit("auth", AUTH_RATE_LIMIT):
        raise ValueError("注册尝试过于频繁，请稍后再试")
    username = form.get("username", "")[:MAX_USERNAME_LEN].strip()
    nickname = form.get("nickname", "")[:MAX_NICKNAME_LEN].strip()
    password = form.get("password", "")
    if not username or not username.replace("_", "").isalnum():
        raise ValueError("用户名只能包含字母、数字和下划线")
    if not nickname:
        raise ValueError("昵称不能为空")
    if len(password) < 8 or password != form.get("confirm_password", ""):
        raise ValueError("密码设置不合法")
    salt_hex, password_hash = hash_password(password)
    with handler._db_conn() as conn:
        if user_repository.username_exists(conn, username):
            raise ValueError("用户名已存在")
        now = utc_now()
        role = "admin" if user_repository.count_users(conn) == 0 else "member"
        user_id = user_repository.create_user(conn, username, nickname, salt_hex, password_hash, role, now)
        conn.commit()
    append_log("register_ok", remote_ip, user_agent, {"username": username, "role": role})
    handler.send_response(303)
    handler._security_headers()
    handler._set_session_cookie(user_id)
    handler.send_header("Location", "/")
    handler.end_headers()
    return True


def login(handler, form: dict[str, str], remote_ip: str, user_agent: str) -> bool:
    if handler.path != "/login":
        return False
    if not handler._is_gate_open():
        handler._redirect("/gate")
        return True
    if not handler._check_rate_limit("auth", AUTH_RATE_LIMIT):
        raise ValueError("登录尝试过于频繁，请稍后再试")
    username = form.get("username", "")[:MAX_USERNAME_LEN].strip()
    password = form.get("password", "")
    with handler._db_conn() as conn:
        row = user_repository.find_user_auth_by_username(conn, username)
        if not row or not verify_password(password, row["password_salt"], row["password_hash"]):
            append_log("login_failed", remote_ip, user_agent, {"username": username})
            handler._render_login(error="用户名或密码错误")
            return True
        user_repository.touch_last_login(conn, row["id"], utc_now())
        conn.commit()
        user_id = row["id"]
    append_log("login_ok", remote_ip, user_agent, {"username": username})
    handler.send_response(303)
    handler._security_headers()
    handler._set_session_cookie(user_id)
    handler.send_header("Location", "/")
    handler.end_headers()
    return True
