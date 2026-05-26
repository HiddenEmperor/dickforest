from __future__ import annotations

import os
from collections import defaultdict, deque
from datetime import timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "forum.db"
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{DB_PATH}")
LOG_PATH = BASE_DIR / "submissions.log"
UPLOAD_DIR = BASE_DIR / "uploads"
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8443"))
ALLOWED_IPS = {
    ip.strip()
    for ip in os.environ.get("ALLOWED_IPS", "127.0.0.1").split(",")
    if ip.strip()
}
ALLOW_ALL_IPS = "*" in ALLOWED_IPS or "0.0.0.0/0" in ALLOWED_IPS
SESSION_SECRET = os.environ.get("FORUM_SESSION_SECRET", "")
GATE_PASSWORD_SHA256 = os.environ.get("FORUM_PASSWORD_SHA256", "")
GATE_SECRET = os.environ.get("FORUM_GATE_SECRET", "")
TLS_CERT_PATH = os.environ.get("TLS_CERT_PATH", str(BASE_DIR / "tls" / "cert.pem"))
TLS_KEY_PATH = os.environ.get("TLS_KEY_PATH", str(BASE_DIR / "tls" / "key.pem"))
DISPLAY_TZ = timezone(timedelta(hours=8))
RATE_LIMIT_WINDOW = int(os.environ.get("RATE_LIMIT_WINDOW", "600"))
AUTH_RATE_LIMIT = int(os.environ.get("AUTH_RATE_LIMIT", "12"))
WRITE_RATE_LIMIT = int(os.environ.get("WRITE_RATE_LIMIT", "30"))
READ_RATE_LIMIT = int(os.environ.get("READ_RATE_LIMIT", "240"))

MAX_USERNAME_LEN = 24
MAX_NICKNAME_LEN = 40
MAX_BIO_LEN = 240
MAX_TITLE_LEN = 120
MAX_POST_LEN = 4000
MAX_COMMENT_LEN = 2000
MAX_UPLOAD_SIZE = 5 * 1024 * 1024
COOKIE_MAX_AGE = 60 * 60 * 24 * 30
POSTS_PER_PAGE = 5
ROLE_OPTIONS = ("member", "moderator", "admin")
ROLE_LABELS = {
    "member": "成员",
    "moderator": "版主",
    "admin": "管理员",
}
CATEGORY_OPTIONS = (
    ("general", "综合"),
    ("qna", "问答"),
    ("share", "分享"),
    ("notice", "公告"),
)
CATEGORY_LABELS = dict(CATEGORY_OPTIONS)
RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
