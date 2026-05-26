from __future__ import annotations

from ..services import write_actions
from ..utils import append_log


def handle_post(handler) -> None:
    if not handler._is_allowed():
        handler._reject(403, "Access is limited to the approved network.")
        return
    remote_ip = handler.client_address[0]
    user_agent = handler.headers.get("User-Agent", "")[:400]
    form: dict[str, str] = {}
    try:
        form, files = handler._read_submission()
        handler._validate_csrf(form)

        if write_actions.submit_gate(handler, form, remote_ip, user_agent):
            return
        if write_actions.register(handler, form, remote_ip, user_agent):
            return
        if write_actions.login(handler, form, remote_ip, user_agent):
            return

        current_user = handler._current_user()
        if not handler._is_gate_open():
            handler._redirect("/gate")
            return
        if not current_user:
            handler._redirect("/login")
            return

        if write_actions.create_post(handler, current_user, form, files, remote_ip, user_agent):
            return
        if write_actions.create_comment(handler, current_user, form, files, remote_ip, user_agent):
            return
        if write_actions.update_profile(handler, current_user, form, remote_ip, user_agent):
            return
        if write_actions.update_role(handler, current_user, form, remote_ip, user_agent):
            return
        if write_actions.handle_post_routes(handler, current_user, form, files, remote_ip, user_agent):
            return
        if write_actions.handle_comment_routes(handler, current_user, form, files, remote_ip, user_agent):
            return

        handler._reject(404, "Not found")
    except PermissionError as exc:
        handler._handle_form_error(handler.path, str(exc), form)
    except ValueError as exc:
        handler._handle_form_error(handler.path, str(exc), form)
    except Exception as exc:
        append_log("server_error", remote_ip, user_agent, {"path": handler.path, "error": repr(exc)})
        handler._handle_form_error(handler.path, "服务器处理请求时发生错误", form)
