from __future__ import annotations

import ssl
import socket
from http.server import ThreadingHTTPServer

from forum_app.config import ALLOWED_IPS, HOST, PORT, TLS_CERT_PATH, TLS_KEY_PATH
from forum_app.db import init_db
from forum_app.handler import ForumHandler


class ForumHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64

    def __init__(self, server_address, request_handler_class, ssl_context: ssl.SSLContext):
        super().__init__(server_address, request_handler_class)
        self.ssl_context = ssl_context

    def process_request_thread(self, request, client_address) -> None:  # type: ignore[override]
        ssl_request = None
        try:
            request.settimeout(8)
            ssl_request = self.ssl_context.wrap_socket(
                request,
                server_side=True,
                do_handshake_on_connect=False,
            )
            ssl_request.settimeout(8)
            ssl_request.do_handshake()
            ssl_request.settimeout(60)
            self.finish_request(ssl_request, client_address)
        except (ssl.SSLError, socket.timeout, ConnectionError, OSError) as exc:
            if self._is_ignorable_ssl_error(exc):
                return
            raise
        finally:
            self.shutdown_request(ssl_request or request)

    def handle_error(self, request, client_address) -> None:  # type: ignore[override]
        exc = getattr(__import__("sys"), "exception", lambda: None)()
        if isinstance(exc, (ssl.SSLError, socket.timeout, ConnectionError, OSError)) and self._is_ignorable_ssl_error(exc):
            return
        super().handle_error(request, client_address)

    @staticmethod
    def _is_ignorable_ssl_error(exc: BaseException) -> bool:
        text = str(exc).upper()
        return any(
            marker in text
            for marker in (
                "TLSV1_ALERT_UNKNOWN_CA",
                "SSLV3_ALERT_CERTIFICATE_UNKNOWN",
                "HTTP_REQUEST",
                "WRONG_VERSION_NUMBER",
                "UNEXPECTED_EOF_WHILE_READING",
                "UNKNOWN_PROTOCOL",
                "TIMED OUT",
                "BROKEN PIPE",
                "CONNECTION RESET",
            )
        )


def main() -> None:
    init_db()
    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ssl_context.load_cert_chain(TLS_CERT_PATH, TLS_KEY_PATH)
    server = ForumHTTPServer((HOST, PORT), ForumHandler, ssl_context)
    print(f"Serving forum on {HOST}:{PORT} for {sorted(ALLOWED_IPS)}")
    server.serve_forever()


if __name__ == "__main__":
    main()
