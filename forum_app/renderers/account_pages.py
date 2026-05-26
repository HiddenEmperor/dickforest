from __future__ import annotations

from ..config import MAX_BIO_LEN, MAX_NICKNAME_LEN, ROLE_OPTIONS
from ..utils import flash_script, role_badge
from .template_engine import render_template


def render_profile_page(current_user: dict, csrf_token: str, stats: dict, notice: str = "", error: str = "") -> str:
    return render_template(
        "profile.html",
        current_user=current_user,
        csrf_token=csrf_token,
        stats=stats,
        notice=notice,
        error=error,
        role_class="role-admin" if current_user["role"] == "admin" else "role-moderator" if current_user["role"] == "moderator" else "",
        role_label=role_badge(current_user["role"]),
        max_nickname_len=MAX_NICKNAME_LEN,
        max_bio_len=MAX_BIO_LEN,
        flash_script_html=flash_script(),
    )


def render_admin_page(current_user: dict, csrf_token: str, users: list[dict], notice: str = "", error: str = "") -> str:
    normalized_users = []
    for user in users:
        normalized_users.append(
            {
                **user,
                "role_label": role_badge(user["role"]),
                "role_options": [{"value": role, "label": role_badge(role), "selected": role == user["role"]} for role in ROLE_OPTIONS],
            }
        )
    return render_template(
        "admin.html",
        current_user=current_user,
        csrf_token=csrf_token,
        users=normalized_users,
        notice=notice,
        error=error,
        flash_script_html=flash_script(),
    )
