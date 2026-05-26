#!/usr/bin/env bash
set -euo pipefail

SERVICE_NAME="linyiqi-web.service"
ACTION="${1:-restart}"

case "$ACTION" in
  start|stop|restart|status)
    ;;
  logs)
    exec sudo journalctl -u "$SERVICE_NAME" -n "${2:-120}" --no-pager
    ;;
  *)
    echo "Usage: ./run.sh [start|stop|restart|status|logs [lines]]" >&2
    exit 1
    ;;
esac

exec sudo systemctl "$ACTION" "$SERVICE_NAME"
