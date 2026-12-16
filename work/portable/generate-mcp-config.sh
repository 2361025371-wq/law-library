#!/bin/sh
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PY=${PYTHON:-python3}
if ! command -v "$PY" >/dev/null 2>&1; then echo "需要 Python 3.11+，命令为 python3"; exit 1; fi
export LAW_DATA_DIR="$DIR/data"
export LAW_SOURCE_ROOT="$DIR/sources"
export LAW_RUNTIME_DIR="$DIR/runtime"
exec "$PY" -X utf8 "$DIR/app/client_config.py" --output "$DIR/mcp-config.json" --install-dir "$DIR"
