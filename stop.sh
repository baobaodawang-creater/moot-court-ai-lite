#!/usr/bin/env bash
set -euo pipefail

PORTS=(8000 5173)

for port in "${PORTS[@]}"; do
  pids="$(lsof -t -iTCP:"${port}" -sTCP:LISTEN 2>/dev/null || true)"
  if [[ -n "$pids" ]]; then
    echo "停止端口 ${port} 上的进程: $pids"
    kill $pids 2>/dev/null || true
    sleep 1
    remain="$(lsof -t -iTCP:"${port}" -sTCP:LISTEN 2>/dev/null || true)"
    if [[ -n "$remain" ]]; then
      echo "强制结束端口 ${port} 上的进程: $remain"
      kill -9 $remain 2>/dev/null || true
    fi
  else
    echo "端口 ${port} 无运行进程"
  fi
done

echo "✅ 停止完成"
