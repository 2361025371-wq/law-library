#!/bin/sh
set -eu
BASE=${1:?"用法：sh ./merge-parts.sh <完整包名.tar.gz>"}
OUT=${2:-"$BASE"}
i=1
: > "$OUT"
while [ -f "$BASE.part-$(printf '%02d' "$i")" ]; do
  cat "$BASE.part-$(printf '%02d' "$i")" >> "$OUT"
  echo "已合并第 $i 个分卷"
  i=$((i+1))
done
if [ "$i" -eq 1 ]; then echo "未找到分卷：$BASE.part-01" >&2; exit 1; fi
echo "已生成：$OUT"
