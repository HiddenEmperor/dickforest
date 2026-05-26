from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from http import cookies

from ..config import COOKIE_MAX_AGE, GATE_PASSWORD_SHA256, GATE_SECRET, SESSION_SECRET
from ..utils import cookie_secure_attr

FLASH_COOKIE_NAME = "forum_flash"


def parse_cookies(handler) -> cookies.SimpleCookie:
    jar = cookies.SimpleCookie()
    if handler.headers.get("Cookie"):
        jar.load(handler.headers.get("Cookie"))
    return jar


def ensure_csrf_token(handler) -> tuple[str, bool]:
    jar = parse_cookies(handler)
    if "forum_csrf" in jar and jar["forum_csrf"].value:
        return jar["forum_csrf"].value, False
    return secrets.token_urlsafe(24), True


def set_csrf_cookie(handler, token: str) -> None:
    cookie = cookies.SimpleCookie()
    cookie["forum_csrf"] = token
    cookie["forum_csrf"]["path"] = "/"
    cookie["forum_csrf"]["samesite"] = "Strict"
    if cookie_secure_attr():
        cookie["forum_csrf"]["secure"] = True
    handler.send_header("Set-Cookie", cookie.output(header="").strip())


def set_flash_cookie(handler, notice: str = "", error: str = "") -> None:
    payload = {}
    if notice:
        payload["notice"] = notice
    if error:
        payload["error"] = error
    cookie = cookies.SimpleCookie()
    cookie[FLASH_COOKIE_NAME] = base64.urlsafe_b64encode(
        json.dumps(payload, ensure_ascii=False).encode("utf-8")
    ).decode("ascii")
    cookie[FLASH_COOKIE_NAME]["path"] = "/"
    cookie[FLASH_COOKIE_NAME]["httponly"] = True
    cookie[FLASH_COOKIE_NAME]["samesite"] = "Strict"
    cookie[FLASH_COOKIE_NAME]["max-age"] = 15
    if cookie_secure_attr():
        cookie[FLASH_COOKIE_NAME]["secure"] = True
    handler.send_header("Set-Cookie", cookie.output(header="").strip())


def read_flash_cookie(handler) -> dict[str, str]:
    jar = parse_cookies(handler)
    if FLASH_COOKIE_NAME not in jar or not jar[FLASH_COOKIE_NAME].value:
        return {}
    raw = jar[FLASH_COOKIE_NAME].value
    try:
        decoded = base64.urlsafe_b64decode(raw.encode("ascii")).decode("utf-8")
        payload = json.loads(decoded)
    except Exception:
        return {}
    return {
        "notice": str(payload.get("notice", "") or ""),
        "error": str(payload.get("error", "") or ""),
    }


def clear_flash_cookie(handler) -> None:
    cookie = cookies.SimpleCookie()
    cookie[FLASH_COOKIE_NAME] = ""
    cookie[FLASH_COOKIE_NAME]["path"] = "/"
    cookie[FLASH_COOKIE_NAME]["httponly"] = True
    cookie[FLASH_COOKIE_NAME]["samesite"] = "Strict"
    cookie[FLASH_COOKIE_NAME]["max-age"] = 0
    if cookie_secure_attr():
        cookie[FLASH_COOKIE_NAME]["secure"] = True
    handler.send_header("Set-Cookie", cookie.output(header="").strip())


def session_payload(handler, user_id: int) -> str:
    return f"{user_id}|{handler.headers.get('User-Agent', '')[:400]}"


def make_session_signature(handler, user_id: int) -> str:
    return hmac.new(SESSION_SECRET.encode("utf-8"), session_payload(handler, user_id).encode("utf-8"), hashlib.sha256).hexdigest()


def set_session_cookie(handler, user_id: int) -> None:
    cookie = cookies.SimpleCookie()
    cookie["forum_session"] = f"{user_id}:{make_session_signature(handler, user_id)}"
    cookie["forum_session"]["path"] = "/"
    cookie["forum_session"]["httponly"] = True
    cookie["forum_session"]["samesite"] = "Strict"
    cookie["forum_session"]["max-age"] = COOKIE_MAX_AGE
    if cookie_secure_attr():
        cookie["forum_session"]["secure"] = True
    handler.send_header("Set-Cookie", cookie.output(header="").strip())


def clear_session_cookie(handler) -> None:
    cookie = cookies.SimpleCookie()
    cookie["forum_session"] = ""
    cookie["forum_session"]["path"] = "/"
    cookie["forum_session"]["httponly"] = True
    cookie["forum_session"]["samesite"] = "Strict"
    cookie["forum_session"]["max-age"] = 0
    if cookie_secure_attr():
        cookie["forum_session"]["secure"] = True
    handler.send_header("Set-Cookie", cookie.output(header="").strip())


def make_gate_signature(handler) -> str:
    payload = handler.headers.get("User-Agent", "")[:400]
    return hmac.new(GATE_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def is_gate_open(handler) -> bool:
    if not GATE_PASSWORD_SHA256 or not GATE_SECRET:
        return True
    jar = parse_cookies(handler)
    if "forum_gate" not in jar:
        return False
    return hmac.compare_digest(jar["forum_gate"].value, make_gate_signature(handler))


def set_gate_cookie(handler) -> None:
    cookie = cookies.SimpleCookie()
    cookie["forum_gate"] = make_gate_signature(handler)
    cookie["forum_gate"]["path"] = "/"
    cookie["forum_gate"]["httponly"] = True
    cookie["forum_gate"]["samesite"] = "Strict"
    cookie["forum_gate"]["max-age"] = COOKIE_MAX_AGE
    if cookie_secure_attr():
        cookie["forum_gate"]["secure"] = True
    handler.send_header("Set-Cookie", cookie.output(header="").strip())


def clear_gate_cookie(handler) -> None:
    cookie = cookies.SimpleCookie()
    cookie["forum_gate"] = ""
    cookie["forum_gate"]["path"] = "/"
    cookie["forum_gate"]["httponly"] = True
    cookie["forum_gate"]["samesite"] = "Strict"
    cookie["forum_gate"]["max-age"] = 0
    if cookie_secure_attr():
        cookie["forum_gate"]["secure"] = True
    handler.send_header("Set-Cookie", cookie.output(header="").strip())


def validate_csrf(handler, form: dict[str, str]) -> None:
    jar = parse_cookies(handler)
    cookie_token = jar["forum_csrf"].value if "forum_csrf" in jar else ""
    if not cookie_token or not form.get("csrf_token") or cookie_token != form["csrf_token"]:
        raise PermissionError("CSRF 校验失败，请刷新页面后重试")
