#!/usr/bin/env bash
# agent - 一键启动（Linux / macOS）
set -e
cd "$(dirname "$0")"

if [ ! -x ".venv/bin/python" ]; then
  echo "[1/4] 创建虚拟环境..."
  python3 -m venv .venv
fi

echo "[2/4] 安装依赖..."
.venv/bin/python -m pip install -r requirements.txt -q

if [ ! -f ".env" ]; then
  echo "[提示] 未找到 .env，已从 .env.example 复制，请填入 DEEPSEEK_API_KEY"
  cp .env.example .env
fi

echo "[3/4] 启动服务: http://127.0.0.1:8000"
echo "[4/4] 按 Ctrl+C 停止"
exec .venv/bin/python -m app.main
