from .account_pages import render_admin_page, render_profile_page
from .auth_pages import render_gate_page, render_login_page, render_register_page
from .forum_pages import render_forum_page
from .post_pages import render_comment_edit_page, render_post_form_page, render_post_page

__all__ = [
    "render_admin_page",
    "render_comment_edit_page",
    "render_forum_page",
    "render_gate_page",
    "render_login_page",
    "render_post_form_page",
    "render_post_page",
    "render_profile_page",
    "render_register_page",
]
