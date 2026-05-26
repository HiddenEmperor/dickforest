from __future__ import annotations

from http.server import BaseHTTPRequestHandler

from .controllers import handle_get, handle_head, handle_post
from .handler_support import ForumHandlerSupport


class ForumHandler(ForumHandlerSupport, BaseHTTPRequestHandler):
    server_version = "DickForest/3.1"

    def do_GET(self) -> None:
        handle_get(self)

    def do_HEAD(self) -> None:
        handle_head(self)

    def do_POST(self) -> None:
        handle_post(self)
