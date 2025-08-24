#!/bin/bash

# UR5e 关节控制器启动脚本

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
cd "$SCRIPT_DIR"

echo "🎮 启动 UR5e 关节控制器"
echo "激活虚拟环境..."

if [ ! -d "venv" ]; then
    echo "❌ 虚拟环境不存在，请先运行："
    echo "python3 -m venv venv && source venv/bin/activate && pip install websockets"
    exit 1
fi

source venv/bin/activate
echo "✅ 虚拟环境已激活"

echo "启动关节控制器..."
python3 scripts/ur5e_controller.py
