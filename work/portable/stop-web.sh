#!/bin/sh
set -eu
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
PID_FILE="$DIR/runtime/web.pid"
if [ -f "$PID_FILE" ]; then
  PID=$(cat "$PID_FILE")
  if kill -0 "$PID" 2>/dev/null; then kill "$PID"; echo "已停止进程 $PID"; else echo "进程已退出"; fi
  rm -f "$PID_FILE"
else
  echo "未找到后台进程记录；前台运行时请用 Ctrl+C 停止"
fi
