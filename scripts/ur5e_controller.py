#!/usr/bin/env python3

import asyncio
import websockets
import json
import time
import math
from datetime import datetime

class UR5eController:
    def __init__(self, websocket_url="ws://localhost:9090"):
        self.websocket_url = websocket_url
        self.websocket = None
        self.joint_names = [
            'shoulder_pan_joint', 'shoulder_lift_joint', 'elbow_joint',
            'wrist_1_joint', 'wrist_2_joint', 'wrist_3_joint'
        ]
        
        # UR5e 关节限制 (弧度)
        self.joint_limits = {
            'shoulder_pan_joint': (-math.pi, math.pi),
            'shoulder_lift_joint': (-math.pi, math.pi), 
            'elbow_joint': (-math.pi, math.pi),
            'wrist_1_joint': (-math.pi, math.pi),
            'wrist_2_joint': (-math.pi, math.pi),
            'wrist_3_joint': (-math.pi, math.pi)
        }
        
        # 预设位置
        self.preset_positions = {
            'home': [0.0, -1.57, 0.0, -1.57, 0.0, 0.0],
            'position1': [0.8, -1.0, 0.8, -1.3, 1.57, 0.0],
            'position2': [0.0, -1.2, 1.0, -1.0, 1.57, 0.0], 
            'position3': [-0.8, -1.0, 0.8, -1.3, 1.57, 0.0],
            'safe': [0.0, -0.5, 0.3, -1.2, 1.57, 0.0]
        }
        
        self.current_joint_positions = [0.0] * 6
        
    async def connect(self):
        """连接到 rosbridge WebSocket 服务器"""
        try:
            self.websocket = await websockets.connect(self.websocket_url)
            print(f"✓ 已连接到 rosbridge: {self.websocket_url}")
            
            # 订阅当前关节状态
            await self.subscribe_joint_states()
            return True
        except Exception as e:
            print(f"✗ 连接失败: {e}")
            return False
    
    async def subscribe_joint_states(self):
        """订阅关节状态话题"""
        subscribe_msg = {
            "op": "subscribe",
            "topic": "/ur5e/joint_states",
            "type": "sensor_msgs/JointState"
        }
        await self.websocket.send(json.dumps(subscribe_msg))
        print("已订阅关节状态话题")
    
    async def send_joint_trajectory(self, joint_positions, duration=3.0):
        """发送关节轨迹命令"""
        if len(joint_positions) != 6:
            print("❌ 错误: 需要6个关节角度值")
            return False
            
        # 检查关节限制
        if not self.check_joint_limits(joint_positions):
            return False
        
        # 构建轨迹消息
        trajectory_msg = {
            "op": "publish",
            "topic": "/ur5e/ur_joint_trajectory_controller/joint_trajectory",
            "msg": {
                "header": {
                    "stamp": {"sec": 0, "nanosec": 0},
                    "frame_id": ""
                },
                "joint_names": self.joint_names,
                "points": [{
                    "positions": joint_positions,
                    "velocities": [],
                    "accelerations": [],
                    "effort": [],
                    "time_from_start": {
                        "sec": int(duration),
                        "nanosec": int((duration - int(duration)) * 1e9)
                    }
                }]
            }
        }
        
        try:
            await self.websocket.send(json.dumps(trajectory_msg))
            print(f"✓ 已发送关节轨迹命令，执行时间: {duration}秒")
            print(f"目标关节角度: {[f'{angle:.3f}' for angle in joint_positions]}")
            return True
        except Exception as e:
            print(f"❌ 发送命令失败: {e}")
            return False
    
    def check_joint_limits(self, joint_positions):
        """检查关节角度是否在安全范围内"""
        for i, (joint_name, position) in enumerate(zip(self.joint_names, joint_positions)):
            min_limit, max_limit = self.joint_limits[joint_name]
            if position < min_limit or position > max_limit:
                print(f"❌ 关节 {joint_name} 角度 {position:.3f} 超出安全范围 [{min_limit:.3f}, {max_limit:.3f}]")
                return False
        return True
    
    async def listen_for_joint_states(self):
        """监听关节状态更新"""
        try:
            async for message in self.websocket:
                data = json.loads(message)
                
                if "topic" in data and data["topic"] == "/ur5e/joint_states":
                    msg = data["msg"]
                    if "name" in msg and "position" in msg:
                        # 提取arm joint positions
                        arm_positions = []
                        for joint_name in self.joint_names:
                            if joint_name in msg["name"]:
                                idx = msg["name"].index(joint_name)
                                arm_positions.append(msg["position"][idx])
                        
                        if len(arm_positions) == 6:
                            self.current_joint_positions = arm_positions
                            
        except websockets.exceptions.ConnectionClosed:
            print("WebSocket 连接已断开")
        except Exception as e:
            print(f"监听关节状态时出错: {e}")
    
    def print_current_positions(self):
        """打印当前关节位置"""
        print("\n📍 当前关节角度:")
        for i, (name, pos) in enumerate(zip(self.joint_names, self.current_joint_positions)):
            print(f"  {i+1}. {name}: {pos:+.3f} rad ({math.degrees(pos):+.1f}°)")
    
    def print_preset_positions(self):
        """打印预设位置"""
        print("\n🎯 预设位置:")
        for name, positions in self.preset_positions.items():
            print(f"  {name}: {[f'{p:.2f}' for p in positions]}")
    
    async def interactive_control(self):
        """交互式控制界面"""
        print("\n🎮 UR5e 关节控制器")
        print("=" * 50)
        
        while True:
            print("\n选择控制模式:")
            print("1. 手动输入关节角度")
            print("2. 使用预设位置")
            print("3. 查看当前关节状态")
            print("4. 单个关节控制")
            print("0. 退出")
            
            try:
                choice = input("\n请选择 (0-4): ").strip()
                
                if choice == "0":
                    print("👋 退出控制器")
                    break
                elif choice == "1":
                    await self.manual_joint_control()
                elif choice == "2":
                    await self.preset_position_control()
                elif choice == "3":
                    self.print_current_positions()
                elif choice == "4":
                    await self.single_joint_control()
                else:
                    print("❌ 无效选择")
                    
            except KeyboardInterrupt:
                print("\n👋 退出控制器")
                break
            except Exception as e:
                print(f"❌ 出错: {e}")
    
    async def manual_joint_control(self):
        """手动关节角度输入"""
        print("\n✋ 手动关节角度控制")
        print("请输入6个关节角度 (弧度)，用空格分隔")
        print("范围: -π 到 +π (约 -3.14 到 +3.14)")
        
        self.print_current_positions()
        
        try:
            input_str = input("\n关节角度 (6个数值): ").strip()
            if not input_str:
                print("❌ 输入为空")
                return
                
            angles = [float(x) for x in input_str.split()]
            if len(angles) != 6:
                print(f"❌ 需要6个角度值，您输入了{len(angles)}个")
                return
            
            duration = input("执行时间 (秒, 默认3.0): ").strip()
            duration = float(duration) if duration else 3.0
            
            await self.send_joint_trajectory(angles, duration)
            
        except ValueError:
            print("❌ 输入格式错误，请输入数字")
        except Exception as e:
            print(f"❌ 出错: {e}")
    
    async def preset_position_control(self):
        """预设位置控制"""
        print("\n🎯 预设位置控制")
        self.print_preset_positions()
        
        preset_name = input("\n请输入预设位置名称: ").strip().lower()
        
        if preset_name in self.preset_positions:
            duration = input("执行时间 (秒, 默认4.0): ").strip()
            duration = float(duration) if duration else 4.0
            
            positions = self.preset_positions[preset_name]
            print(f"移动到预设位置: {preset_name}")
            await self.send_joint_trajectory(positions, duration)
        else:
            print(f"❌ 未找到预设位置: {preset_name}")
    
    async def single_joint_control(self):
        """单个关节控制"""
        print("\n🦾 单个关节控制")
        self.print_current_positions()
        
        try:
            joint_index = int(input("\n请选择关节编号 (1-6): ")) - 1
            if joint_index < 0 or joint_index >= 6:
                print("❌ 关节编号必须在1-6之间")
                return
            
            joint_name = self.joint_names[joint_index]
            current_angle = self.current_joint_positions[joint_index]
            
            print(f"当前 {joint_name} 角度: {current_angle:.3f} rad ({math.degrees(current_angle):.1f}°)")
            
            new_angle = float(input("新角度 (弧度): "))
            duration = input("执行时间 (秒, 默认2.0): ").strip()
            duration = float(duration) if duration else 2.0
            
            # 创建新的关节角度数组
            new_positions = self.current_joint_positions.copy()
            new_positions[joint_index] = new_angle
            
            await self.send_joint_trajectory(new_positions, duration)
            
        except ValueError:
            print("❌ 输入格式错误")
        except Exception as e:
            print(f"❌ 出错: {e}")

async def main():
    """主函数"""
    controller = UR5eController()
    
    print("🤖 UR5e WebSocket 关节控制器")
    print("=" * 50)
    
    if not await controller.connect():
        return
    
    # 启动关节状态监听任务
    listen_task = asyncio.create_task(controller.listen_for_joint_states())
    
    # 等待一下让关节状态更新
    await asyncio.sleep(2)
    
    try:
        # 启动交互式控制
        await controller.interactive_control()
    except KeyboardInterrupt:
        print("\n👋 程序已退出")
    finally:
        listen_task.cancel()
        if controller.websocket:
            await controller.websocket.close()

if __name__ == "__main__":
    asyncio.run(main())
