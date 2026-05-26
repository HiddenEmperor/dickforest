from __future__ import annotations

import html

from ..config import MAX_NICKNAME_LEN, MAX_USERNAME_LEN
from ..utils import flash_script
from .shared import auth_shell


def render_login_page(csrf_token: str, error: str = "", notice: str = "") -> str:
    flashes = ""
    if notice:
        flashes += f'<div class="flash ok">{html.escape(notice)}</div>'
    if error:
        flashes += f'<div class="flash err">{html.escape(error)}</div>'
    body = f"""
    {flashes}
    <form method="post" action="/login" class="auth-form">
      <input type="hidden" name="csrf_token" value="{csrf_token}">
      <label for="username">用户名</label>
      <input id="username" type="text" name="username" maxlength="{MAX_USERNAME_LEN}" required>
      <label for="password">密码</label>
      <input id="password" type="password" name="password" autocomplete="current-password" required>
      <button type="submit">进入迪克森林</button>
      <p class="helper">登录后即可进入首页，继续浏览、发帖与回复。</p>
    </form>
    """
    return auth_shell("用户登录", "使用你的账号进入迪克森林。", "active", "", body, flash_script_html=flash_script())


def render_register_page(csrf_token: str, error: str = "", notice: str = "") -> str:
    flashes = ""
    if notice:
        flashes += f'<div class="flash ok">{html.escape(notice)}</div>'
    if error:
        flashes += f'<div class="flash err">{html.escape(error)}</div>'
    body = f"""
    {flashes}
    <form method="post" action="/register" class="auth-form">
      <input type="hidden" name="csrf_token" value="{csrf_token}">
      <label for="username">用户名</label>
      <input id="username" type="text" name="username" maxlength="{MAX_USERNAME_LEN}" placeholder="字母、数字、下划线" required>
      <label for="nickname">昵称</label>
      <input id="nickname" type="text" name="nickname" maxlength="{MAX_NICKNAME_LEN}" placeholder="站内展示名称" required>
      <label for="password">密码</label>
      <input id="password" type="password" name="password" minlength="8" autocomplete="new-password" required>
      <label for="confirm_password">确认密码</label>
      <input id="confirm_password" type="password" name="confirm_password" minlength="8" autocomplete="new-password" required>
      <button type="submit">创建账号</button>
      <p class="helper">创建属于你的账号，用稳定身份参与讨论。</p>
    </form>
    """
    return auth_shell("用户注册", "创建账号并加入迪克森林。", "", "active", body, flash_script_html=flash_script())


def render_gate_page(csrf_token: str, error: str = "", notice: str = "") -> str:
    flashes = ""
    if notice:
        flashes += f'<div class="flash ok">{html.escape(notice)}</div>'
    if error:
        flashes += f'<div class="flash err">{html.escape(error)}</div>'
    body = f"""
    {flashes}
    <form method="post" action="/gate" class="auth-form">
      <input type="hidden" name="csrf_token" value="{csrf_token}">
      <label for="password">访问口令</label>
      <input id="password" type="password" name="password" autocomplete="current-password" required>
      <button type="submit">继续</button>
      <p class="helper">输入访问口令后继续访问站点。</p>
    </form>
    """
    return auth_shell("进入迪克森林", "请输入访问口令。", "", "", body, flash_script_html=flash_script())
