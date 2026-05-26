#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

mkdir -p tls .local

PYTHON_BIN="python3"
if [[ -x .venv/bin/python ]]; then
  PYTHON_BIN="$(pwd)/.venv/bin/python"
fi

if [[ ! -f tls/cert.pem || ! -f tls/key.pem ]]; then
  openssl req -x509 -newkey rsa:2048 -nodes \
    -keyout tls/key.pem \
    -out tls/cert.pem \
    -days 3650 \
    -subj "/CN=127.0.0.1" >/dev/null 2>&1
fi

if [[ ! -f .local/session_secret ]]; then
  openssl rand -hex 32 > .local/session_secret
fi

if [[ ! -f .local/gate_secret ]]; then
  openssl rand -hex 32 > .local/gate_secret
fi

if [[ ! -f .local/gate_password ]]; then
  printf '%s' 'localpass123' > .local/gate_password
fi

HOST=127.0.0.1 \
PORT=8443 \
ALLOWED_IPS=127.0.0.1 \
FORUM_SESSION_SECRET="$(cat .local/session_secret)" \
FORUM_GATE_SECRET="$(cat .local/gate_secret)" \
FORUM_PASSWORD_SHA256="$(sha256sum .local/gate_password | awk '{print $1}')" \
TLS_CERT_PATH="$(pwd)/tls/cert.pem" \
TLS_KEY_PATH="$(pwd)/tls/key.pem" \
"$PYTHON_BIN" server.py
