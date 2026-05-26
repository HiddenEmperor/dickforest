from __future__ import annotations

from ..config import MAX_BIO_LEN, MAX_NICKNAME_LEN, ROLE_OPTIONS, WRITE_RATE_LIMIT
from ..repositories import user_repository
from ..utils import append_log


def update_profile(handler, current_user: dict, form: dict[str, str], remote_ip: str, user_agent: str) -> bool:
    if handler.path != "/profile":
        return False
    if not handler._check_rate_limit("write", WRITE_RATE_LIMIT):
        raise ValueError("资料修改过于频繁，请稍后再试")
    nickname = form.get("nickname", "")[:MAX_NICKNAME_LEN].strip()
    if not nickname:
        raise ValueError("昵称不能为空")
    with handler._db_conn() as conn:
        user_repository.update_profile(conn, current_user["id"], nickname, form.get("bio", "")[:MAX_BIO_LEN].strip())
        conn.commit()
    append_log("profile_update", remote_ip, user_agent, {"user_id": current_user["id"]})
    handler._redirect_with_flash("/profile", notice="资料已更新")
    return True


def update_role(handler, current_user: dict, form: dict[str, str], remote_ip: str, user_agent: str) -> bool:
    if handler.path != "/admin/role":
        return False
    if not handler._check_rate_limit("write", WRITE_RATE_LIMIT):
        raise ValueError("后台操作过于频繁，请稍后再试")
    if current_user["role"] != "admin":
        handler._reject(403, "管理员权限不足")
        return True
    user_id_raw = form.get("user_id", "")
    role = form.get("role", "")
    if not user_id_raw.isdigit() or role not in ROLE_OPTIONS:
        raise ValueError("角色参数不合法")
    with handler._db_conn() as conn:
        user_repository.update_role(conn, int(user_id_raw), role)
        conn.commit()
    append_log("role_update", remote_ip, user_agent, {"admin_id": current_user["id"], "target_user_id": int(user_id_raw), "role": role})
    handler._redirect_with_flash("/admin", notice="角色已更新")
    return True
