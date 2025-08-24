## WSL2 + ROS 2 (Jazzy) + Windows Webots (R2025a) 一体化教程（含 rosbridge）

本教程介绍在 Windows 上运行 Webots，可视化与仿真；在 WSL2 中运行 ROS 2 节点与 rosbridge，并给出两种启动方式与常见问题排查。

### 前置条件
- Windows 已安装 Webots（建议 R2025a 及以上）。
- WSL2（Ubuntu）内已安装 ROS 2 Jazzy 与 `webots_ros2_*` 包。
- 本仓库已包含 `launch/multirobot_overlay.launch.py`，支持：
  - `start_rosbridge`（是否启动 rosbridge）
  - `rosbridge_port`（默认 9090）
  - `external_webots`（是否连接外部 Webots）
  - `webots_port`（Webots 控制端口，默认 1234）

---

### 方式一（推荐）：由 launch 自动拉起 Webots（无需手动打开 Webots）
1) 在 WSL2 中准备环境
```bash
source /opt/ros/jazzy/setup.bash
export WEBOTS_HOME="/mnt/c/Program Files/Webots"
```
2) 确保 Windows 未手动打开 Webots（避免端口冲突）。
3) 启动
```bash
ros2 launch ~/webots_overlay/launch/multirobot_overlay.launch.py start_rosbridge:=true
```
4) 访问 rosbridge（从 Windows/浏览器/前端）
   - 先查 WSL IP：
```bash
hostname -I
```
   - 在前端使用：`ws://<WSL_IP>:9090`

若看到 `Waiting for at least 1 matching subscription(s)...`，这是定时 `ros2 topic pub --once` 在等待订阅者的提示。稍等片刻，或增大定时器延迟（10–15 秒）再试即可。

---

### 方式二：使用外部 Webots（你在 Windows 手动打开 Webots）
此方式用于你希望自己控制 Webots 窗口与世界文件时。

1) 在 Windows 手动启动 Webots 并监听 1234 端口
```powershell
"C:\Program Files\Webots\msys64\mingw64\bin\webots.exe" --port=1234
```
2) 在所用的 world 中添加一个 Supervisor 机器人，名称必须为 `Ros2Supervisor`，controller 设置为 `<extern>`，并勾选 supervisor。例如：
```
Robot {
  name "Ros2Supervisor"
  controller "<extern>"
  supervisor TRUE
}
```
3) 在 WSL2 中准备环境与（可选）修正 nameserver（详见下节“网络与 DNS 修正”）
```bash
source /opt/ros/jazzy/setup.bash
export WEBOTS_HOME="/mnt/c/Program Files/Webots"
```
4) 启动（连接外部 Webots）
```bash
ros2 launch ~/webots_overlay/launch/multirobot_overlay.launch.py \
  start_rosbridge:=true external_webots:=true webots_port:=1234
```
5) 访问 rosbridge：`ws://<WSL_IP>:9090`

---

### 网络与 DNS 修正（WSL2 → Windows IP）
`webots_ros2_driver` 在 WSL2 中会从 `/etc/resolv.conf` 的 `nameserver` 读取“宿主机 IP”。部分系统该值可能错误，导致 `Cannot connect to Webots instance`。

临时修正步骤：
```bash
# 取默认网关（通常为真正的 Windows 宿主机 IP）
GATEWAY=$(ip route | awk '/default/ {print $3; exit}')
echo "$GATEWAY"

sudo cp /etc/resolv.conf /etc/resolv.conf.bak
echo "nameserver $GATEWAY" | sudo tee /etc/resolv.conf
cat /etc/resolv.conf
```

连通性自检：
```bash
timeout 2 bash -lc "</dev/tcp/$GATEWAY/1234" ; echo $?
# 返回 0 表示 WSL → Windows:1234 可达
```

持久化（可选）：
```bash
# /etc/wsl.conf 中禁用自动生成 resolv.conf
sudo tee /etc/wsl.conf >/dev/null <<'EOF'
[network]
generateResolvConf = false
EOF

# 关闭并重启 WSL 后，手动写入 resolv.conf
```

---

### 端口与防火墙
- Windows 放行 1234 端口（如需）：
```powershell
netsh advfirewall firewall add rule name="Webots TCP 1234" dir=in action=allow protocol=TCP localport=1234
```
- Windows 监听检查：
```powershell
netstat -ano | findstr :1234
```
- WSL2 连通性检查：
```bash
timeout 2 bash -lc "</dev/tcp/$GATEWAY/1234" ; echo $?
```

---

### rosbridge 使用与端口
- 启动参数：`start_rosbridge`（默认 false）、`rosbridge_port`（默认 9090）。
- 修改端口：
```bash
ros2 launch ~/webots_overlay/launch/multirobot_overlay.launch.py \
  start_rosbridge:=true rosbridge_port:=9091
```
- 若端口被占用（Address already in use），可结束占用进程或换端口：
```bash
ss -ltpn | grep :9090
kill <PID>
```

---

### 常见问题排查
- Cannot connect to Webots instance
  - 确认 Windows 端 1234 已监听；WSL 到 1234 可达（/dev/tcp 测试应返回 0）。
  - 外部 Webots 模式需确保 world 中存在 `Ros2Supervisor` `<extern>` 机器人。
  - 修正 `/etc/resolv.conf` 的 nameserver 为默认网关 IP。
- Waiting for at least 1 matching subscription(s)...
  - 正常现象，表示一次性发布在等待订阅者。延长定时器或等待即可。
- 端口冲突（9090/1234）
  - 避免同时运行两个 Webots；检查端口占用并释放或更换端口。

---

### 启动参数摘要
- `start_rosbridge`：是否启动 rosbridge（默认 false）
- `rosbridge_port`：rosbridge 端口（默认 9090）
- `external_webots`：是否连接外部 Webots（默认 false）
- `webots_port`：Webots 控制端口（默认 1234）

以上如遇问题，可把启动日志与 `ss -ltpn`、`netstat -ano | findstr :1234`、`hostname -I` 输出一起反馈，以便快速定位。


