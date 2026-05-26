from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
import time
from datetime import datetime
from http import cookies
from urllib.parse import quote_plus

from .config import CATEGORY_LABELS, DISPLAY_TZ, LOG_PATH, RATE_BUCKETS, RATE_LIMIT_WINDOW, ROLE_LABELS
def utc_now() -> str:
    return datetime.now(DISPLAY_TZ).strftime("%Y-%m-%d %H:%M:%S UTC+8")


def role_badge(role: str) -> str:
    return ROLE_LABELS.get(role, role)


def category_label(slug: str) -> str:
    return CATEGORY_LABELS.get(slug, slug)


def valid_category(slug: str) -> bool:
    return slug in CATEGORY_LABELS


def append_log(kind: str, remote_ip: str, user_agent: str, payload: dict) -> None:
    line = (
        f"[{utc_now()}] kind={kind} ip={remote_ip} ua={user_agent!r} "
        + " ".join(f"{key}={value!r}" for key, value in payload.items())
        + "\n"
    )
    with LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(line)


def within_rate_limit(bucket: str, limit: int, window: int = RATE_LIMIT_WINDOW) -> bool:
    now = time.time()
    q = RATE_BUCKETS[bucket]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    return True


def pbkdf2_hash(password: str, salt_hex: str) -> str:
    salt = bytes.fromhex(salt_hex)
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000).hex()


def hash_password(password: str) -> tuple[str, str]:
    salt_hex = secrets.token_hex(16)
    return salt_hex, pbkdf2_hash(password, salt_hex)


def verify_password(password: str, salt_hex: str, password_hash: str) -> bool:
    return hmac.compare_digest(pbkdf2_hash(password, salt_hex), password_hash)


def ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    cols = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def page_url(page: int, category: str = "") -> str:
    params = [f"page={page}"]
    if category and category != "all":
        params.append(f"category={quote_plus(category)}")
    return "/?" + "&".join(params)


def query_int(params: dict[str, list[str]], key: str, default: int = 1) -> int:
    raw = params.get(key, [str(default)])[0]
    return int(raw) if raw.isdigit() and int(raw) > 0 else default


def base_styles() -> str:
    return """
    :root {
      --bg: #ecdfcb;
      --bg-deep: #e2d0b7;
      --panel: rgba(255, 251, 245, 0.95);
      --panel-soft: rgba(255, 247, 238, 0.74);
      --ink: #1f2937;
      --muted: #6b7280;
      --line: #d8c3ac;
      --accent: #983b18;
      --accent-deep: #7c2d12;
      --accent-soft: #f5dfcf;
      --ok: #166534;
      --ok-bg: #dcfce7;
      --err: #991b1b;
      --err-bg: #fee2e2;
      --warn: #92400e;
      --warn-bg: #ffedd5;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      color: var(--ink);
      font-family: Georgia, "Times New Roman", serif;
      background:
        radial-gradient(circle at top left, rgba(152,59,24,0.18), transparent 24%),
        radial-gradient(circle at right 20%, rgba(31,41,55,0.08), transparent 28%),
        linear-gradient(135deg, var(--bg-deep), var(--bg));
      min-height: 100vh;
    }
    a { color: inherit; }
    .eyebrow {
      display: inline-flex;
      align-items: center;
      padding: 6px 10px;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent);
      font-size: 13px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }
    .flash {
      border-radius: 16px;
      padding: 12px 14px;
      margin-bottom: 14px;
      overflow: hidden;
      transition:
        height 420ms linear,
        opacity 320ms linear,
        margin-bottom 420ms linear,
        padding-top 420ms linear,
        padding-bottom 420ms linear,
        border-width 420ms linear;
    }
    .flash.ok { background: var(--ok-bg); color: var(--ok); }
    .flash.err { background: var(--err-bg); color: var(--err); }
    .flash.warn { background: var(--warn-bg); color: var(--warn); }
    input, textarea, button, select { font: inherit; }
    input[type="text"], input[type="password"], textarea, select {
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 14px 16px;
      background: rgba(255,255,255,0.86);
      color: var(--ink);
      outline: none;
    }
    textarea { resize: vertical; }
    button {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      border: 0;
      border-radius: 999px;
      background: var(--accent);
      color: #fff;
      padding: 12px 18px;
      min-height: 44px;
      line-height: 1.2;
      cursor: pointer;
    }
    .ghost-btn {
      background: transparent;
      color: var(--muted);
      border: 1px solid var(--line);
    }
    .danger-btn {
      background: #b91c1c;
    }
    .meta { color: var(--muted); font-size: 14px; }
    .role-badge, .status-badge {
      display: inline-flex;
      align-items: center;
      padding: 5px 10px;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent-deep);
      font-size: 13px;
      margin-left: 8px;
    }
    .role-admin { background: #fde68a; color: #92400e; }
    .role-moderator { background: #dbeafe; color: #1d4ed8; }
    .status-pinned { background: #ffedd5; color: #9a3412; }
    .status-locked { background: #e5e7eb; color: #374151; }
    .upload-picker {
      margin-top: 12px;
      width: 100%;
      min-width: 0;
      padding: 0;
      border-radius: 18px;
      outline: none;
    }
    .upload-input {
      position: absolute;
      width: 1px;
      height: 1px;
      padding: 0;
      margin: -1px;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
      white-space: nowrap;
      border: 0;
    }
    .upload-label {
      display: flex;
      align-items: center;
      justify-content: flex-start;
      gap: 12px;
      width: 100%;
      min-width: 0;
      padding: 12px 16px;
      border-radius: 18px;
      border: 1px dashed var(--line);
      background: rgba(255,255,255,0.72);
      color: var(--muted);
      cursor: pointer;
      transition: transform 120ms ease, border-color 120ms ease, background 120ms ease;
    }
    .upload-picker:focus .upload-label,
    .upload-picker:focus-within .upload-label {
      border-color: var(--accent);
      background: rgba(255,255,255,0.92);
      box-shadow: 0 0 0 3px rgba(152,59,24,0.10);
    }
    .upload-label:hover {
      transform: translateY(-1px);
      border-color: var(--accent);
      background: rgba(255,255,255,0.9);
    }
    .upload-plus {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex: 0 0 34px;
      width: 34px;
      height: 34px;
      border-radius: 12px;
      background: var(--accent-soft);
      color: var(--accent-deep);
      font-size: 24px;
      line-height: 1;
    }
    .upload-helper {
      margin-top: 8px;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.5;
    }
    .upload-status {
      margin-top: 6px;
      color: var(--accent-deep);
      font-size: 13px;
      line-height: 1.5;
      word-break: break-word;
    }
    .upload-preview {
      margin-top: 12px;
      margin-bottom: 12px;
      display: grid;
      gap: 10px;
    }
    .upload-preview-frame {
      position: relative;
      min-height: 220px;
    }
    .upload-preview-title {
      display: flex;
      grid-column: 1 / -1;
      align-items: center;
      justify-content: center;
      color: rgba(91, 74, 58, 0.5);
      font-size: 13px;
      line-height: 1.4;
      letter-spacing: 0.08em;
      margin-bottom: 4px;
    }
    .upload-preview-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 12px;
      align-items: stretch;
    }
    .upload-preview-item {
      position: relative;
      min-height: 180px;
    }
    .upload-preview-image {
      display: block;
      width: 100%;
      height: 180px;
      object-fit: cover;
      object-position: center;
      border-radius: 18px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.82);
      position: relative;
      z-index: 2;
    }
    .upload-preview-badge {
      position: absolute;
      right: 10px;
      bottom: 10px;
      z-index: 3;
      display: inline-flex;
      align-items: center;
      padding: 4px 10px;
      border-radius: 999px;
      background: rgba(31, 41, 55, 0.72);
      color: #fff;
      font-size: 12px;
      line-height: 1;
    }
    .upload-clear {
      width: 100%;
    }
    """


def editor_page_styles(shell_width: str = "980px") -> str:
    return f"""
    .shell {{ width: min({shell_width}, calc(100% - 32px)); margin: 28px auto 48px; }}
    .panel {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: 0 20px 60px rgba(31,41,55,0.10);
      padding: 24px;
    }}
    .toolbar {{ display: flex; gap: 10px; flex-wrap: wrap; margin-top: 16px; }}
    .nav-link {{
      color: var(--muted);
      text-decoration: none;
      padding: 10px 14px;
      border-radius: 999px;
      background: rgba(255,255,255,0.62);
      border: 1px solid var(--line);
    }}
    form {{ display: grid; }}
    label {{ display: block; font-size: 14px; margin: 14px 0 8px; color: var(--muted); }}
    button {{ margin-top: 18px; }}
    """


def management_page_styles() -> str:
    return """
    .shell { width: min(1120px, calc(100% - 32px)); margin: 28px auto 48px; }
    .hero, .panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: 0 20px 60px rgba(31,41,55,0.10);
    }
    .hero { padding: 24px; }
    .panel { padding: 22px; margin-top: 18px; }
    .toolbar { display: flex; gap: 10px; margin-top: 16px; flex-wrap: wrap; }
    .nav-link {
      color: var(--muted);
      text-decoration: none;
      padding: 10px 14px;
      border-radius: 999px;
      background: rgba(255,255,255,0.62);
      border: 1px solid var(--line);
    }
    .stat-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 14px;
      margin-top: 20px;
    }
    .stat-card {
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 16px;
      background: var(--panel-soft);
    }
    .stat-card strong { display: block; font-size: 28px; margin-bottom: 8px; }
    .profile-form button { margin-top: 18px; }
    .admin-panel {
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 24px;
      box-shadow: 0 20px 60px rgba(31,41,55,0.10);
      padding: 22px;
    }
    .admin-toolbar { display: flex; gap: 10px; margin: 18px 0; flex-wrap: wrap; }
    table { width: 100%; border-collapse: collapse; margin-top: 16px; }
    th, td {
      border-bottom: 1px solid var(--line);
      padding: 14px 10px;
      text-align: left;
      vertical-align: top;
    }
    .role-form { display: flex; gap: 8px; align-items: center; }
    .role-form button { padding: 10px 14px; min-height: 44px; }
    @media (max-width: 820px) { .stat-grid { grid-template-columns: 1fr; } }
    """


def flash_script() -> str:
    return """
  <script>
    (() => {
      document.querySelectorAll('.flash').forEach((node) => {
        window.setTimeout(() => {
          const computed = window.getComputedStyle(node);
          const nextNode = node.nextElementSibling;
          node.style.height = `${node.offsetHeight}px`;
          node.style.opacity = '1';
          node.style.marginBottom = computed.marginBottom;
          node.style.paddingTop = computed.paddingTop;
          node.style.paddingBottom = computed.paddingBottom;
          node.style.borderWidth = computed.borderWidth;
          if (nextNode) {
            const nextComputed = window.getComputedStyle(nextNode);
            nextNode.style.marginTop = nextComputed.marginTop;
            nextNode.style.transition = 'margin-top 420ms linear';
          }
          requestAnimationFrame(() => {
            node.style.height = '0px';
            node.style.opacity = '0';
            node.style.marginBottom = '0px';
            node.style.paddingTop = '0px';
            node.style.paddingBottom = '0px';
            node.style.borderWidth = '0px';
            if (nextNode) {
              nextNode.style.marginTop = '0px';
            }
          });
          node.addEventListener('transitionend', (event) => {
            if (event.propertyName === 'height') {
              node.remove();
              if (nextNode) {
                nextNode.style.transition = '';
                nextNode.style.marginTop = '';
              }
            }
          }, { once: true });
        }, 3400);
      });
    })();
  </script>
    """


def cookie_secure_attr() -> bool:
    return True
