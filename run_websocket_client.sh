#!/bin/bash

# UR5e WebSocket 客户端启动脚本
# 激活虚拟环境并运行监控脚本

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR"

echo "🚀 启动 UR5e WebSocket 监控客户端"
echo "激活虚拟环境..."

if [ ! -d "venv" ]; then
    echo "❌ 虚拟环境不存在，请先运行："
    echo "python3 -m venv venv && source venv/bin/activate && pip install websockets"
    exit 1
fi

source venv/bin/activate
echo "✅ 虚拟环境已激活"

echo "启动 WebSocket 客户端..."
python3 scripts/websocket_client.py
