# UR5e WebSocket 实时监控

这个项目实现了通过 rosbridge WebSocket 实时监控 UR5e 机械臂的运动状态。

## 功能特性

- **实时位置显示**: 显示 UR5e 末端执行器的实时 X、Y、Z 坐标
- **任务状态监控**: 显示当前抓取任务的状态（移动、抓取、放置等）
- **目标点位追踪**: 显示当前正在执行的目标点位（1、2、3）
- **WebSocket 连接**: 通过 rosbridge 实现低延迟数据传输

## 使用方法

### 1. 启动 UR5e 仿真（带 rosbridge）
```bash
ros2 launch ~/webots_overlay/launch/multirobot_overlay.launch.py start_rosbridge:=true
```

### 2. 运行 WebSocket 监控客户端
```bash
# 方法1: 使用便捷脚本
./run_websocket_client.sh

# 方法2: 手动激活虚拟环境
source venv/bin/activate
python3 scripts/websocket_client.py
```

## 监控数据说明

### 发布的话题：
- `/ur5e/current_target_point` (std_msgs/Int32): 当前目标点位（1-3）
- `/ur5e/task_status` (std_msgs/String): 任务状态描述
- `/ur5e/end_effector_pose` (geometry_msgs/PoseStamped): 末端执行器位置

### 显示模式：
1. **实时模式**: 连续显示末端位置变化
2. **定期模式**: 每2秒显示完整状态信息

## 输出示例

```
🤖 UR5e WebSocket 监控器启动
==================================================
✓ 已连接到 rosbridge: ws://localhost:9090
已订阅话题: /ur5e/current_target_point (std_msgs/Int32)
已订阅话题: /ur5e/task_status (std_msgs/String)
已订阅话题: /ur5e/end_effector_pose (geometry_msgs/PoseStamped)

🔄 开始监听数据...

============================================================
📊 [2025-01-25 01:30:15] UR5e 机械臂状态监控
🎯 当前目标点位: 2
📋 当前任务状态: 移动到抓取位置 2
📍 末端执行器位置:
   X:   +0.385 米
   Y:   +0.612 米
   Z:   +1.145 米
============================================================
```

## 技术实现

- **正向运动学计算**: 使用简化的 DH 参数计算末端执行器位置
- **WebSocket 通信**: 基于 rosbridge_websocket 协议
- **异步处理**: 使用 Python asyncio 实现高效的数据处理
- **实时更新**: 支持高频率位置更新显示

## 依赖要求

- Python 3.12+
- websockets 库
- ROS 2 Jazzy
- rosbridge_suite

## 故障排除

1. **连接失败**: 确保 rosbridge_websocket 在端口 9090 运行
2. **无数据显示**: 检查 UR5e 仿真是否正常启动
3. **虚拟环境问题**: 重新创建虚拟环境并安装依赖
