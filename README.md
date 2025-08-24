# UR5e Webots Overlay 项目

这是一个基于 ROS 2 和 Webots 的 UR5e 机械臂仿真和控制项目，支持 WebSocket 实时监控和反向控制。

## 🚀 项目特性

### 核心功能
- **UR5e 仿真**: 基于 Webots 的高保真机械臂仿真
- **循环抓取**: 自动在3个点位间执行抓取任务  
- **实时监控**: 通过 WebSocket 实时显示机械臂状态
- **反向控制**: Python CLI 工具精确控制关节角度
- **WSL 兼容**: 完整支持 WSL2 + Windows Webots 环境

### 技术栈
- **ROS 2 Jazzy**: 机器人操作系统
- **Webots**: 机器人仿真平台
- **rosbridge_websocket**: ROS 与 Web 技术桥接
- **Python asyncio**: 异步 WebSocket 通信
- **WSL2**: Linux 子系统支持

## 📁 项目结构

```
webots_overlay/
├── launch/                          # ROS 2 启动文件
│   └── multirobot_overlay.launch.py
├── scripts/                         # Python 脚本
│   ├── ur5e_pick_cycle.py          # 循环抓取任务
│   ├── websocket_client.py         # WebSocket 监控客户端
│   ├── ur5e_controller.py          # 基础关节控制器
│   ├── ur5e_advanced_controller.py # 高级命令行控制器
│   └── test_action_server.py       # 测试工具
├── docs/                           # 文档
│   ├── README_websocket.md         # WebSocket 监控说明
│   ├── README_control.md           # 反向控制说明
│   └── WSL_ROS2_Windows_Webots_guide.md  # WSL 环境配置
├── run_*.sh                        # 便捷启动脚本
├── requirements.txt                # Python 依赖
└── README.md                       # 主文档 (本文件)
```

## 🛠️ 快速开始

### 1. 环境要求
- Ubuntu 24.04 (WSL2 推荐) 
- ROS 2 Jazzy
- Python 3.12+
- Webots R2023b+ (Windows/Linux)

### 2. 依赖安装
```bash
# 安装 Python 虚拟环境和 WebSocket 依赖
python3 -m venv venv
source venv/bin/activate
pip install websockets

# 安装 ROS 2 相关包 (如果未安装)
sudo apt install ros-jazzy-webots-ros2*
sudo apt install ros-jazzy-rosbridge-suite
```

### 3. 基础使用

**启动仿真 (终端1):**
```bash
ros2 launch ~/webots_overlay/launch/multirobot_overlay.launch.py start_rosbridge:=true
```

**启动监控 (终端2):**
```bash
./run_websocket_client.sh
```

**启动控制器 (终端3):**
```bash
./run_advanced_controller.sh
```

## 🎮 使用场景

### 场景1: 自动循环抓取演示
```bash
# 启动自动循环抓取
ros2 launch ~/webots_overlay/launch/multirobot_overlay.launch.py start_rosbridge:=true enable_pick_cycle:=true

# 监控机械臂状态
./run_websocket_client.sh
```

### 场景2: 手动精确控制
```bash
# 启动仿真 (不启用自动抓取)
ros2 launch ~/webots_overlay/launch/multirobot_overlay.launch.py start_rosbridge:=true

# 使用高级控制器
./run_advanced_controller.sh

# 控制器命令示例:
ur5e> go home              # 回到初始位置
ur5e> go pick1 4.0         # 移动到抓取位置1
ur5e> seq demo_cycle       # 执行演示序列
```

### 场景3: 实时数据分析
```bash
# 启动监控客户端
./run_websocket_client.sh

# 选择模式:
# 1. 实时模式 - 连续显示末端位置
# 2. 定期模式 - 每2秒显示完整状态
```

## 📊 功能详解

### WebSocket 实时监控
- 当前目标点位 (1/2/3)
- 任务状态 (移动/抓取/放置等)
- 末端执行器实时坐标 (X/Y/Z)
- 关节角度实时更新

### 反向控制能力
- 手动关节角度输入
- 预设位置快速切换
- 运动序列自动执行
- 安全限制检查

### WSL 兼容性
- 完整的 WSL2 + Windows Webots 支持
- 网络配置自动化
- 防火墙设置指导
- 故障排除文档

## 📚 详细文档

- [WebSocket 监控系统](README_websocket.md)
- [反向控制系统](README_control.md)  
- [WSL 环境配置指南](WSL_ROS2_Windows_Webots_guide.md)

## 🛡️ 安全注意事项

1. **关节限制**: 所有关节角度限制在 ±π 弧度范围
2. **缓慢移动**: 建议使用较长执行时间避免剧烈运动
3. **安全位置**: 复杂操作前移动到安全位置
4. **紧急停止**: 随时可用 Ctrl+C 停止程序

## 🐛 故障排除

### 常见问题
1. **无法连接 Webots**: 检查 WSL 网络配置和防火墙
2. **WebSocket 连接失败**: 确认 rosbridge 在端口 9090 运行
3. **关节不响应**: 检查 action server 连接状态
4. **虚拟环境问题**: 重新创建 venv 并安装依赖

### 调试工具
```bash
# 测试 action server 连接
ros2 launch ~/webots_overlay/launch/multirobot_overlay.launch.py test_action_server:=true

# 检查话题状态  
ros2 topic list | grep ur5e
ros2 topic echo /ur5e/joint_states
```

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 许可证

本项目基于 Apache 2.0 许可证开源。

## 🙏 致谢

- [webots_ros2](https://github.com/cyberbotics/webots_ros2) - Webots ROS 2 集成
- [rosbridge_suite](https://github.com/RobotWebTools/rosbridge_suite) - ROS WebSocket 桥接
- UR5e 机械臂仿真模型来源于 Webots 官方
