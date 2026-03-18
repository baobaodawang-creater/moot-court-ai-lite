#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
VENV_DIR="$BACKEND_DIR/venv"
ENV_FILE="$BACKEND_DIR/.env"
BACKEND_PORT=8000
FRONTEND_PORT=5173

BACKEND_PID=""
FRONTEND_PID=""

cleanup() {
  echo ""
  echo "正在停止前后端服务..."
  if [[ -n "${BACKEND_PID}" ]] && kill -0 "${BACKEND_PID}" 2>/dev/null; then
    kill "${BACKEND_PID}" 2>/dev/null || true
  fi
  if [[ -n "${FRONTEND_PID}" ]] && kill -0 "${FRONTEND_PID}" 2>/dev/null; then
    kill "${FRONTEND_PID}" 2>/dev/null || true
  fi
  wait 2>/dev/null || true
  echo "已停止。"
}

trap cleanup INT TERM EXIT

check_port() {
  local port="$1"
  if lsof -iTCP:"${port}" -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "端口 ${port} 已被占用，请先执行 ./stop.sh 或手动释放端口。"
    exit 1
  fi
}

echo "🏛️ 启动 AI 模拟法庭..."

if [[ ! -f "$ENV_FILE" ]]; then
  echo "❌ 未找到 backend/.env"
  echo "请先配置环境变量：cp backend/.env.example backend/.env 并填写 API Key"
  exit 1
fi

check_port "$BACKEND_PORT"
check_port "$FRONTEND_PORT"

if [[ ! -d "$VENV_DIR" ]]; then
  echo "📦 创建 Python 虚拟环境..."
  python3 -m venv "$VENV_DIR"
fi

# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

echo "📦 安装后端依赖..."
pip install -U pip >/dev/null
pip install -r "$BACKEND_DIR/requirements.txt"

echo "🚀 启动后端服务 (8000)..."
cd "$BACKEND_DIR"
uvicorn main:app --host 0.0.0.0 --port "$BACKEND_PORT" >/tmp/moot_backend.log 2>&1 &
BACKEND_PID=$!

sleep 1
if ! kill -0 "$BACKEND_PID" 2>/dev/null; then
  echo "❌ 后端启动失败，请查看日志：/tmp/moot_backend.log"
  exit 1
fi

if [[ ! -d "$FRONTEND_DIR/node_modules" ]]; then
  echo "📦 安装前端依赖..."
  cd "$FRONTEND_DIR"
  npm install
fi

echo "🚀 启动前端服务 (5173)..."
cd "$FRONTEND_DIR"
npm run dev >/tmp/moot_frontend.log 2>&1 &
FRONTEND_PID=$!

sleep 1
if ! kill -0 "$FRONTEND_PID" 2>/dev/null; then
  echo "❌ 前端启动失败，请查看日志：/tmp/moot_frontend.log"
  exit 1
fi

echo ""
echo "✅ 启动成功"
echo "🌐 前端访问地址: http://localhost:${FRONTEND_PORT}"
echo "📡 后端文档地址: http://localhost:${BACKEND_PORT}/docs"
echo "🪵 日志文件: /tmp/moot_backend.log /tmp/moot_frontend.log"
echo ""
echo "按 Ctrl+C 可同时停止前后端服务。"

wait "$BACKEND_PID" "$FRONTEND_PID"
