#!/bin/sh
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PY=${PYTHON:-python3}
if ! command -v "$PY" >/dev/null 2>&1; then echo "需要 Python 3.11+，命令为 python3"; exit 1; fi
mkdir -p "$DIR/runtime"
export LAW_DATA_DIR="$DIR/data"
export LAW_SOURCE_ROOT="$DIR/sources"
export LAW_RUNTIME_DIR="$DIR/runtime"
PORT=${LAW_PORT:-8877}
if [ "${1:-}" = "--background" ]; then
  "$PY" -X utf8 "$DIR/app/app.py" --host 127.0.0.1 --port "$PORT" >"$DIR/runtime/web.log" 2>&1 &
  echo $! >"$DIR/runtime/web.pid"
  echo "已后台启动，访问 http://127.0.0.1:$PORT"
else
  echo "访问 http://127.0.0.1:$PORT ，按 Ctrl+C 停止"
  exec "$PY" -X utf8 "$DIR/app/app.py" --host 127.0.0.1 --port "$PORT"
fi
