#!/usr/bin/env python3

import asyncio
import websockets
import json
import time
from datetime import datetime

class UR5eMonitor:
    def __init__(self, websocket_url="ws://localhost:9090"):
        self.websocket_url = websocket_url
        self.websocket = None
        self.current_target = 0
        self.task_status = "初始化"
        self.end_effector_pose = {"x": 0, "y": 0, "z": 0}
        
    async def connect(self):
        """连接到 rosbridge WebSocket 服务器"""
        try:
            self.websocket = await websockets.connect(self.websocket_url)
            print(f"✓ 已连接到 rosbridge: {self.websocket_url}")
            return True
        except Exception as e:
            print(f"✗ 连接失败: {e}")
            return False
    
    async def subscribe_to_topic(self, topic, msg_type):
        """订阅 ROS 话题"""
        subscribe_msg = {
            "op": "subscribe",
            "topic": topic,
            "type": msg_type
        }
        await self.websocket.send(json.dumps(subscribe_msg))
        print(f"已订阅话题: {topic} ({msg_type})")
    
    async def listen_for_messages(self):
        """监听 WebSocket 消息"""
        try:
            while True:
                message = await self.websocket.recv()
                data = json.loads(message)
                
                # 处理不同类型的消息
                if "topic" in data:
                    topic = data["topic"]
                    msg = data["msg"]
                    
                    if topic == "/ur5e/current_target_point":
                        self.current_target = msg["data"]
                        self.print_status()
                    
                    elif topic == "/ur5e/task_status":
                        self.task_status = msg["data"]
                        self.print_status()
                    
                    elif topic == "/ur5e/end_effector_pose":
                        pose = msg["pose"]["position"]
                        self.end_effector_pose = {
                            "x": round(pose["x"], 3),
                            "y": round(pose["y"], 3),
                            "z": round(pose["z"], 3)
                        }
                        self.print_pose()
                        
        except websockets.exceptions.ConnectionClosed:
            print("WebSocket 连接已断开")
        except Exception as e:
            print(f"监听消息时出错: {e}")
    
    def print_status(self):
        """打印当前状态"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"\n[{timestamp}] UR5e 状态更新:")
        print(f"  🎯 当前目标点: {self.current_target}")
        print(f"  📋 任务状态: {self.task_status}")
        print(f"  📍 末端位置: X={self.end_effector_pose['x']:.3f}m, "
              f"Y={self.end_effector_pose['y']:.3f}m, Z={self.end_effector_pose['z']:.3f}m")
    
    def print_pose(self):
        """仅打印末端位置（实时更新）"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"\r[{timestamp}] 末端位置: "
              f"X={self.end_effector_pose['x']:+.3f}m, "
              f"Y={self.end_effector_pose['y']:+.3f}m, "
              f"Z={self.end_effector_pose['z']:+.3f}m", end="", flush=True)
    
    async def run(self):
        """运行监控器"""
        print("🤖 UR5e WebSocket 监控器启动")
        print("=" * 50)
        
        if not await self.connect():
            return
        
        # 订阅相关话题
        await self.subscribe_to_topic("/ur5e/current_target_point", "std_msgs/Int32")
        await self.subscribe_to_topic("/ur5e/task_status", "std_msgs/String")
        await self.subscribe_to_topic("/ur5e/end_effector_pose", "geometry_msgs/PoseStamped")
        
        print("\n🔄 开始监听数据...")
        print("按 Ctrl+C 退出\n")
        
        # 开始监听
        await self.listen_for_messages()

class SimpleMonitor:
    """简化版监控器，定期显示状态"""
    def __init__(self, websocket_url="ws://localhost:9090"):
        self.monitor = UR5eMonitor(websocket_url)
        
    async def run_with_periodic_display(self):
        """运行带定期显示的监控器"""
        # 启动 WebSocket 监听
        monitor_task = asyncio.create_task(self.monitor.run())
        
        # 启动定期显示任务
        display_task = asyncio.create_task(self.periodic_display())
        
        try:
            await asyncio.gather(monitor_task, display_task)
        except KeyboardInterrupt:
            print("\n\n👋 监控器已停止")
    
    async def periodic_display(self):
        """定期显示完整状态"""
        await asyncio.sleep(5)  # 等待连接建立
        
        while True:
            await asyncio.sleep(2)  # 每2秒显示一次完整状态
            print("\n" + "="*60)
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"📊 [{timestamp}] UR5e 机械臂状态监控")
            print(f"🎯 当前目标点位: {self.monitor.current_target}")
            print(f"📋 当前任务状态: {self.monitor.task_status}")
            pose = self.monitor.end_effector_pose
            print(f"📍 末端执行器位置:")
            print(f"   X: {pose['x']:+8.3f} 米")
            print(f"   Y: {pose['y']:+8.3f} 米") 
            print(f"   Z: {pose['z']:+8.3f} 米")
            print("="*60)

async def main():
    """主函数"""
    print("选择监控模式:")
    print("1. 实时模式 (连续显示末端位置)")
    print("2. 定期模式 (每2秒显示完整状态)")
    
    try:
        choice = input("请选择 (1 或 2): ").strip()
        
        if choice == "1":
            monitor = UR5eMonitor()
            await monitor.run()
        elif choice == "2":
            monitor = SimpleMonitor()
            await monitor.run_with_periodic_display()
        else:
            print("无效选择，使用默认实时模式")
            monitor = UR5eMonitor()
            await monitor.run()
            
    except KeyboardInterrupt:
        print("\n👋 程序已退出")

if __name__ == "__main__":
    asyncio.run(main())
