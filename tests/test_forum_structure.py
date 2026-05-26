from __future__ import annotations

from pathlib import Path

import pytest

from forum_app.database.factory import create_backend
from forum_app.renderers.post_pages import render_comment_edit_page, render_post_form_page
from forum_app.repositories import comment_repository, post_repository, user_repository, vote_repository
from forum_app.services import auth_actions, comment_actions, data_access, voting, write_actions


class DummyHandler:
    def __init__(self, db_path: Path) -> None:
        self.backend = create_backend(f"sqlite:///{db_path}")
        self.backend.init_schema()
        self.path = "/"
        self.client_address = ("127.0.0.1", 443)
        self.headers = {}
        self.redirect_target = None
        self.render_login_error = None
        self.gate_open = True

    def _db_conn(self):
        return self.backend.connect()

    def _check_rate_limit(self, scope: str, limit: int) -> bool:
        return True

    def _is_gate_open(self) -> bool:
        return self.gate_open

    def _save_image_from_form(self, form, files):
        return ""

    def _save_images_from_form(self, form, files, scope="misc"):
        return []

    def _render_login(self, error: str = "", notice: str = "") -> None:
        self.render_login_error = error

    def _render_gate(self, error: str = "", notice: str = "") -> None:
        self.render_gate_error = error

    def send_response(self, status: int) -> None:
        self.status = status

    def _security_headers(self) -> None:
        pass

    def send_header(self, key: str, value: str) -> None:
        if key == "Location":
            self.redirect_target = value

    def end_headers(self) -> None:
        pass

    def _set_session_cookie(self, user_id: int) -> None:
        self.session_user_id = user_id

    def _set_gate_cookie(self) -> None:
        self.gate_cookie_set = True

    def _redirect(self, target: str) -> None:
        self.redirect_target = target

    def _redirect_with_flash(self, target: str, notice: str = "", error: str = "") -> None:
        self.redirect_target = target
        self.flash_notice = notice
        self.flash_error = error

    def _fetch_post(self, post_id: int):
        return data_access.fetch_post(self, post_id)

    def _fetch_comment(self, comment_id: int):
        return data_access.fetch_comment(self, comment_id)

    def _fetch_comments(self, current_user: dict, post_id: int):
        return data_access.fetch_comments(self, current_user, post_id)

    def _current_user(self):
        return getattr(self, "current_user", None)

    def _can_edit_post(self, user: dict, post: dict) -> bool:
        return user["id"] == post["user_id"] or user["role"] in {"moderator", "admin"}

    def _can_delete_post(self, user: dict, post: dict) -> bool:
        return self._can_edit_post(user, post)

    def _can_edit_comment(self, user: dict, comment: dict) -> bool:
        return user["id"] == comment["user_id"] or user["role"] in {"moderator", "admin"}

    def _can_delete_comment(self, user: dict, comment: dict) -> bool:
        return self._can_edit_comment(user, comment)

    def _can_moderate(self, user: dict) -> bool:
        return user["role"] in {"moderator", "admin"}

    def _set_vote(self, current_user: dict, target_type: str, target_id: int, value: int) -> None:
        voting.set_vote(self, current_user, target_type, target_id, value)

    def _wants_json(self) -> bool:
        return False

    def _respond_json(self, payload: dict, status: int = 200) -> None:
        self.json_payload = payload
        self.status = status

    def _safe_next_path(self, raw_path: str, default: str = "/") -> str:
        return raw_path or default


@pytest.fixture
def handler(tmp_path: Path) -> DummyHandler:
    return DummyHandler(tmp_path / "test_forum.db")


def test_template_migration_pages_render(handler: DummyHandler) -> None:
    html_post_form = render_post_form_page(
        {"nickname": "tester"},
        "csrf-token",
        "create",
        "/posts",
        {"category_slug": "general", "title": "标题", "body": "正文"},
    )
    html_comment_form = render_comment_edit_page(
        {"nickname": "tester"},
        "csrf-token",
        {"id": 2, "body": "回复", "image_path": ""},
        1,
    )
    assert "发布主题" in html_post_form
    assert "编辑回复" in html_comment_form


def test_repository_crud_and_vote_flow(handler: DummyHandler) -> None:
    with handler._db_conn() as conn:
        user_id = user_repository.create_user(conn, "alice", "Alice", "aa", "bb", "admin", "2026-01-01 00:00:00 UTC+8")
        post_id = post_repository.create_post(conn, user_id, "general", "主题", "内容", "", "[]", "2026-01-01 00:00:00 UTC+8", "127.0.0.1", "pytest")
        comment_id = comment_repository.create_comment(conn, post_id, user_id, "回复", "", "[]", "2026-01-01 00:00:01 UTC+8", "127.0.0.1", "pytest")
        vote_repository.upsert_vote(conn, user_id, "post", post_id, 1, "2026-01-01 00:00:02 UTC+8")
        conn.commit()

    handler.current_user = {"id": user_id, "role": "admin"}
    post = data_access.fetch_post(handler, post_id)
    comments = data_access.fetch_comments(handler, handler.current_user, post_id)
    assert post is not None
    assert post["upvotes"] == 1
    assert post["image_paths_list"] == []
    assert len(comments) == 1
    assert comments[0]["body"] == "回复"
    assert comments[0]["image_paths_list"] == []
    assert post_repository.post_exists(handler._db_conn(), post_id)
    assert comment_repository.comment_exists(handler._db_conn(), comment_id)


def test_service_register_login_post_comment(handler: DummyHandler, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(auth_actions, "append_log", lambda *args, **kwargs: None)
    monkeypatch.setattr(auth_actions, "GATE_PASSWORD_SHA256", "configured")
    monkeypatch.setattr(auth_actions, "GATE_SECRET", "configured")

    handler.path = "/register"
    assert write_actions.register(
        handler,
        {"username": "tester", "nickname": "Tester", "password": "password123", "confirm_password": "password123"},
        "127.0.0.1",
        "pytest",
    )
    assert handler.redirect_target == "/"
    current_user = {"id": handler.session_user_id, "nickname": "Tester", "role": "admin"}

    handler.path = "/login"
    assert write_actions.login(handler, {"username": "tester", "password": "password123"}, "127.0.0.1", "pytest")
    assert handler.session_user_id == current_user["id"]

    handler.path = "/posts"
    assert write_actions.create_post(
        handler,
        current_user,
        {"category_slug": "general", "title": "新主题", "body": "正文"},
        {},
        "127.0.0.1",
        "pytest",
    )
    post_id = int(handler.redirect_target.split("/posts/")[1].split("?")[0])

    handler.path = "/comments"
    assert write_actions.create_comment(
        handler,
        current_user,
        {"post_id": str(post_id), "body": "第一条回复"},
        {},
        "127.0.0.1",
        "pytest",
    )
    post = data_access.fetch_post(handler, post_id)
    comments = data_access.fetch_comments(handler, current_user, post_id)
    assert post is not None
    assert post["title"] == "新主题"
    assert len(comments) == 1


def test_vote_toggle_without_page_refresh_payload_logic(handler: DummyHandler) -> None:
    with handler._db_conn() as conn:
        user_id = user_repository.create_user(conn, "bob", "Bob", "aa", "bb", "member", "2026-01-01 00:00:00 UTC+8")
        post_id = post_repository.create_post(conn, user_id, "general", "主题", "内容", "", "[]", "2026-01-01 00:00:00 UTC+8", "127.0.0.1", "pytest")
        conn.commit()
    current_user = {"id": user_id, "role": "member"}
    voting.set_vote(handler, current_user, "post", post_id, 1)
    first = data_access.fetch_post(handler, post_id)
    voting.set_vote(handler, current_user, "post", post_id, 1)
    second = data_access.fetch_post(handler, post_id)
    assert first["upvotes"] == 1
    assert second["upvotes"] == 0


def test_comment_submit_error_stays_on_post_page(handler: DummyHandler, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(comment_actions, "append_log", lambda *args, **kwargs: None)
    with handler._db_conn() as conn:
        user_id = user_repository.create_user(conn, "charlie", "Charlie", "aa", "bb", "member", "2026-01-01 00:00:00 UTC+8")
        post_id = post_repository.create_post(conn, user_id, "general", "主题", "内容", "", "[]", "2026-01-01 00:00:00 UTC+8", "127.0.0.1", "pytest")
        conn.commit()

    current_user = {"id": user_id, "nickname": "Charlie", "role": "member"}
    handler.current_user = current_user
    rendered = {}

    def fake_render_post(target_handler, target_user, target_post_id, notice: str = "", error: str = ""):
        rendered["post_id"] = target_post_id
        rendered["error"] = error

    monkeypatch.setattr(data_access, "fetch_post", lambda _handler, target_post_id: {"id": target_post_id, "user_id": user_id, "category_slug": "general", "title": "主题", "body": "内容", "is_pinned": 0, "is_locked": 0, "created_at": "", "updated_at": "", "image_path": "", "image_paths_list": [], "author_name": "Charlie", "author_role": "member", "upvotes": 0, "downvotes": 0, "current_vote": 0})
    monkeypatch.setattr("forum_app.services.rendering.render_post", fake_render_post)

    import forum_app.services.rendering as rendering_module
    rendering_module.handle_form_error(handler, "/comments", "回复正文和图片至少填写一项", form={"post_id": str(post_id)})

    assert rendered["post_id"] == post_id
    assert rendered["error"] == "回复正文和图片至少填写一项"
