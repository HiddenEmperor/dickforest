from __future__ import annotations

import json
from cgi import FieldStorage, parse_header
from urllib.parse import parse_qs

from .config import *
from .db import connect as connect_db
from .repositories import user_repository
from .renderers.pages import *
from .services import auth, data_access, permissions, rendering, voting
from .uploads import *
from .utils import *


class ForumHandlerSupport:
    def _db_conn(self):
        return connect_db()

    def _security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'unsafe-inline' 'self'; script-src 'unsafe-inline' 'self'; img-src 'self' data: blob:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'",
        )

    def _parse_cookies(self) -> cookies.SimpleCookie:
        return auth.parse_cookies(self)

    def _ensure_csrf_token(self) -> tuple[str, bool]:
        return auth.ensure_csrf_token(self)

    def _set_csrf_cookie(self, token: str) -> None:
        auth.set_csrf_cookie(self, token)

    def _session_payload(self, user_id: int) -> str:
        return auth.session_payload(self, user_id)

    def _make_session_signature(self, user_id: int) -> str:
        return auth.make_session_signature(self, user_id)

    def _set_session_cookie(self, user_id: int) -> None:
        auth.set_session_cookie(self, user_id)

    def _clear_session_cookie(self) -> None:
        auth.clear_session_cookie(self)

    def _make_gate_signature(self) -> str:
        return auth.make_gate_signature(self)

    def _is_gate_open(self) -> bool:
        return auth.is_gate_open(self)

    def _set_gate_cookie(self) -> None:
        auth.set_gate_cookie(self)

    def _clear_gate_cookie(self) -> None:
        auth.clear_gate_cookie(self)

    def _is_allowed(self) -> bool:
        return ALLOW_ALL_IPS or self.client_address[0] in ALLOWED_IPS

    def _check_rate_limit(self, scope: str, limit: int) -> bool:
        user = self._current_user()
        actor = f"user:{user['id']}" if user else f"ip:{self.client_address[0]}"
        return within_rate_limit(f"{scope}:{actor}", limit)

    def _reject(self, status: int, message: str) -> None:
        body = f"<html><body><h1>{status}</h1><p>{html.escape(message)}</p></body></html>".encode("utf-8")
        self.send_response(status)
        self._security_headers()
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _redirect(self, target: str) -> None:
        self.send_response(303)
        self._security_headers()
        self.send_header("Location", target)
        self.end_headers()

    def _redirect_with_flash(self, target: str, notice: str = "", error: str = "") -> None:
        self.send_response(303)
        self._security_headers()
        auth.set_flash_cookie(self, notice=notice, error=error)
        self.send_header("Location", target)
        self.end_headers()

    def _wants_json(self) -> bool:
        return "application/json" in self.headers.get("Accept", "") or self.headers.get("X-Requested-With", "") == "fetch"

    def _vote_payload(self, current_user: dict | None, target_type: str, target_id: int) -> dict:
        target = self._fetch_post(target_id) if target_type == "post" else self._fetch_comment(target_id)
        if not target:
            raise ValueError("目标不存在")
        self._apply_vote_state(current_user, [target], target_type)
        return {"ok": True, "target_type": target_type, "target_id": target_id, "upvotes": target["upvotes"], "downvotes": target["downvotes"], "current_vote": target["current_vote"]}

    def _respond_json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._security_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_form(self) -> dict[str, str]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 32768:
            raise ValueError("请求体不合法")
        raw = self.rfile.read(length).decode("utf-8", errors="replace")
        parsed = parse_qs(raw, keep_blank_values=True)
        return {key: values[0].strip() for key, values in parsed.items()}

    def _read_submission(self) -> tuple[dict[str, str], dict[str, dict]]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > (MAX_UPLOAD_SIZE + 65536):
            raise ValueError("请求体不合法")
        content_type = self.headers.get("Content-Type", "")
        mime_type, _ = parse_header(content_type)
        if mime_type != "multipart/form-data":
            return self._read_form(), {}
        fs = FieldStorage(fp=self.rfile, headers=self.headers, environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": content_type}, keep_blank_values=True)
        form: dict[str, str] = {}
        files: dict[str, dict] = {}
        if not fs.list:
            return form, files
        for item in fs.list:
            if item.filename:
                upload = {"filename": item.filename, "data": item.file.read(), "type": item.type or ""}
                existing = files.get(item.name)
                if existing is None:
                    files[item.name] = [upload]
                elif isinstance(existing, list):
                    existing.append(upload)
                else:
                    files[item.name] = [existing, upload]
            else:
                form[item.name] = item.value.strip()
        return form, files

    def _save_uploaded_image(self, upload: dict | None) -> str:
        return self._save_uploaded_image_for_scope(upload, "misc")

    def _save_uploaded_image_for_scope(self, upload: dict | None, scope: str) -> str:
        if not upload or not upload.get("data"):
            return ""
        data = upload["data"]
        if len(data) > MAX_UPLOAD_SIZE:
            raise ValueError("图片不能超过 5 MB")
        kind = imghdr.what(None, h=data)
        suffix = { "jpeg": ".jpg", "png": ".png", "gif": ".gif", "webp": ".webp" }.get(kind)
        if not suffix:
            raise ValueError("仅支持 JPG、PNG、GIF、WEBP 图片")
        name = build_upload_path(scope, suffix)
        target = UPLOAD_DIR / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("wb") as fh:
            fh.write(data)
        return name

    def _save_image_from_form(self, form: dict[str, str], files: dict[str, dict]) -> str:
        images = self._save_images_from_form(form, files)
        return images[0] if images else ""

    def _save_images_from_form(self, form: dict[str, str], files: dict[str, dict], scope: str = "misc") -> list[str]:
        saved: list[str] = []
        uploads = files.get("image")
        if uploads:
            upload_list = uploads if isinstance(uploads, list) else [uploads]
            for upload in upload_list:
                stored = self._save_uploaded_image_for_scope(upload, scope)
                if stored:
                    saved.append(stored)
            if saved:
                return saved
        image_data_list = form.get("image_data_list", "").strip()
        image_name_list = form.get("image_name_list", "").strip()
        if image_data_list:
            try:
                data_items = json.loads(image_data_list)
                name_items = json.loads(image_name_list) if image_name_list else []
            except json.JSONDecodeError:
                raise ValueError("粘贴图片数据不合法")
            if not isinstance(data_items, list) or (name_items and not isinstance(name_items, list)):
                raise ValueError("粘贴图片数据不合法")
            for index, image_data in enumerate(data_items):
                image_data = str(image_data).strip()
                image_name = str(name_items[index]).strip() if index < len(name_items) else f"clipboard-image-{index + 1}.png"
                if not image_data:
                    continue
                if not image_data.startswith("data:image/") or "," not in image_data:
                    raise ValueError("粘贴图片数据不合法")
                _, encoded = image_data.split(",", 1)
                try:
                    raw = b64decode(encoded, validate=True)
                except (BinasciiError, ValueError):
                    raise ValueError("粘贴图片解析失败")
                stored = self._save_uploaded_image_for_scope({"filename": image_name, "data": raw, "type": ""}, scope)
                if stored:
                    saved.append(stored)
            return saved
        image_data = form.get("image_data", "").strip()
        image_name = form.get("image_name", "").strip() or "clipboard-image.png"
        if not image_data:
            return []
        if not image_data.startswith("data:image/") or "," not in image_data:
            raise ValueError("粘贴图片数据不合法")
        _, encoded = image_data.split(",", 1)
        try:
            raw = b64decode(encoded, validate=True)
        except (BinasciiError, ValueError):
            raise ValueError("粘贴图片解析失败")
        stored = self._save_uploaded_image_for_scope({"filename": image_name, "data": raw, "type": ""}, scope)
        return [stored] if stored else []

    def _validate_csrf(self, form: dict[str, str]) -> None:
        auth.validate_csrf(self, form)

    def _current_user(self) -> dict | None:
        if not SESSION_SECRET:
            return None
        jar = self._parse_cookies()
        token = jar["forum_session"].value if "forum_session" in jar else ""
        if ":" not in token:
            return None
        user_id_raw, signature = token.split(":", 1)
        if not user_id_raw.isdigit():
            return None
        user_id = int(user_id_raw)
        if not hmac.compare_digest(signature, self._make_session_signature(user_id)):
            return None
        with self._db_conn() as conn:
            return user_repository.get_user_public_by_id(conn, user_id)

    def _apply_vote_state(self, current_user: dict | None, items: list[dict], target_type: str) -> None:
        voting.apply_vote_state(self, current_user, items, target_type)

    def _set_vote(self, current_user: dict, target_type: str, target_id: int, value: int) -> None:
        voting.set_vote(self, current_user, target_type, target_id, value)

    def _safe_next_path(self, raw_path: str, default: str = "/") -> str:
        if not raw_path or not raw_path.startswith("/") or raw_path.startswith("//"):
            return default
        return raw_path

    def _can_moderate(self, user: dict) -> bool:
        return permissions.can_moderate(user)

    def _can_edit_post(self, user: dict, post: dict) -> bool:
        return permissions.can_edit_post(user, post)

    def _can_delete_post(self, user: dict, post: dict) -> bool:
        return permissions.can_delete_post(user, post)

    def _can_edit_comment(self, user: dict, comment: dict) -> bool:
        return permissions.can_edit_comment(user, comment)

    def _can_delete_comment(self, user: dict, comment: dict) -> bool:
        return permissions.can_delete_comment(user, comment)

    def _render_login(self, error: str = "", notice: str = "") -> None:
        rendering.render_login(self, error=error, notice=notice)

    def _render_gate(self, error: str = "", notice: str = "") -> None:
        rendering.render_gate(self, error=error, notice=notice)

    def _render_register(self, error: str = "", notice: str = "") -> None:
        rendering.render_register(self, error=error, notice=notice)

    def _forum_listing(self, current_user: dict, category: str, page: int) -> tuple[list[dict], int]:
        return data_access.forum_listing(self, current_user, category, page)

    def _fetch_recent_replies(self, limit: int = 5) -> list[dict]:
        return data_access.fetch_recent_replies(self, limit)

    def _fetch_post(self, post_id: int) -> dict | None:
        return data_access.fetch_post(self, post_id)

    def _fetch_comments(self, current_user: dict, post_id: int) -> list[dict]:
        return data_access.fetch_comments(self, current_user, post_id)

    def _profile_stats(self, user_id: int) -> dict:
        return data_access.profile_stats(self, user_id)

    def _fetch_users(self) -> list[dict]:
        return data_access.fetch_users(self)

    def _fetch_comment(self, comment_id: int) -> dict | None:
        return data_access.fetch_comment(self, comment_id)

    def _render_forum(self, current_user: dict, category: str, page: int, notice: str = "", error: str = "") -> None:
        rendering.render_forum(self, current_user, category, page, notice=notice, error=error)

    def _render_post(self, current_user: dict, post_id: int, notice: str = "", error: str = "") -> None:
        rendering.render_post(self, current_user, post_id, notice=notice, error=error)

    def _render_post_form(self, current_user: dict, mode: str, action: str, values: dict, notice: str = "", error: str = "") -> None:
        rendering.render_post_form(self, current_user, mode, action, values, notice=notice, error=error)

    def _render_comment_form(self, current_user: dict, comment: dict, post_id: int, notice: str = "", error: str = "") -> None:
        rendering.render_comment_form(self, current_user, comment, post_id, notice=notice, error=error)

    def _render_profile(self, current_user: dict, notice: str = "", error: str = "") -> None:
        rendering.render_profile(self, current_user, notice=notice, error=error)

    def _render_admin(self, current_user: dict, notice: str = "", error: str = "") -> None:
        rendering.render_admin(self, current_user, notice=notice, error=error)

    def _handle_form_error(self, path: str, message: str, form: dict[str, str] | None = None) -> None:
        rendering.handle_form_error(self, path, message, form=form)

    def _consume_flash(self) -> tuple[str, str]:
        payload = auth.read_flash_cookie(self)
        self._clear_flash_cookie_on_response = bool(payload)
        return payload.get("notice", ""), payload.get("error", "")
