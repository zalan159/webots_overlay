#!/usr/bin/env python3

import asyncio
import websockets
import json
import time
import math
from datetime import datetime
import sys

class UR5eAdvancedController:
    def __init__(self, websocket_url="ws://localhost:9090"):
        self.websocket_url = websocket_url
        self.websocket = None
        self.joint_names = [
            'shoulder_pan_joint', 'shoulder_lift_joint', 'elbow_joint',
            'wrist_1_joint', 'wrist_2_joint', 'wrist_3_joint'
        ]
        
        self.current_joint_positions = [0.0] * 6
        
        # 扩展的预设位置
        self.preset_positions = {
            'home': {
                'angles': [0.0, -1.57, 0.0, -1.57, 0.0, 0.0],
                'description': '初始位置'
            },
            'pick1': {
                'angles': [0.8, -1.0, 0.8, -1.3, 1.57, 0.0], 
                'description': '抓取位置1 (左侧)'
            },
            'pick2': {
                'angles': [0.0, -1.2, 1.0, -1.0, 1.57, 0.0],
                'description': '抓取位置2 (中央)'
            },
            'pick3': {
                'angles': [-0.8, -1.0, 0.8, -1.3, 1.57, 0.0],
                'description': '抓取位置3 (右侧)'
            },
            'safe': {
                'angles': [0.0, -0.5, 0.3, -1.2, 1.57, 0.0],
                'description': '安全位置 (高处)'
            },
            'observe': {
                'angles': [0.0, -0.3, 0.0, -0.8, 1.57, 0.0],
                'description': '观察位置'
            }
        }
        
        # 常用的运动序列
        self.motion_sequences = {
            'demo_cycle': [
                ('safe', 2.0),
                ('pick1', 3.0), 
                ('safe', 2.0),
                ('pick2', 3.0),
                ('safe', 2.0),
                ('pick3', 3.0),
                ('home', 3.0)
            ],
            'inspect_positions': [
                ('home', 2.0),
                ('observe', 2.0),
                ('pick1', 2.0),
                ('pick2', 2.0), 
                ('pick3', 2.0),
                ('home', 2.0)
            ]
        }
        
    async def connect(self):
        """连接到 rosbridge WebSocket 服务器"""
        try:
            self.websocket = await websockets.connect(self.websocket_url)
            print(f"✓ 已连接到 rosbridge: {self.websocket_url}")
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
    
    async def send_joint_trajectory(self, joint_positions, duration=3.0):
        """发送关节轨迹命令"""
        trajectory_msg = {
            "op": "publish",
            "topic": "/ur5e/ur_joint_trajectory_controller/joint_trajectory",
            "msg": {
                "header": {"stamp": {"sec": 0, "nanosec": 0}, "frame_id": ""},
                "joint_names": self.joint_names,
                "points": [{
                    "positions": joint_positions,
                    "velocities": [], "accelerations": [], "effort": [],
                    "time_from_start": {
                        "sec": int(duration),
                        "nanosec": int((duration - int(duration)) * 1e9)
                    }
                }]
            }
        }
        
        try:
            await self.websocket.send(json.dumps(trajectory_msg))
            return True
        except Exception as e:
            print(f"❌ 发送命令失败: {e}")
            return False
    
    async def listen_for_joint_states(self):
        """监听关节状态更新"""
        try:
            async for message in self.websocket:
                data = json.loads(message)
                if "topic" in data and data["topic"] == "/ur5e/joint_states":
                    msg = data["msg"]
                    if "name" in msg and "position" in msg:
                        arm_positions = []
                        for joint_name in self.joint_names:
                            if joint_name in msg["name"]:
                                idx = msg["name"].index(joint_name)
                                arm_positions.append(msg["position"][idx])
                        if len(arm_positions) == 6:
                            self.current_joint_positions = arm_positions
        except:
            pass
    
    def print_current_positions(self):
        """打印当前关节位置"""
        print("\n📍 当前关节角度:")
        for i, (name, pos) in enumerate(zip(self.joint_names, self.current_joint_positions)):
            print(f"  {i+1}. {name}: {pos:+.3f} rad ({math.degrees(pos):+.1f}°)")
    
    def print_preset_positions(self):
        """打印预设位置"""
        print("\n🎯 可用预设位置:")
        for name, info in self.preset_positions.items():
            angles_str = [f'{a:.2f}' for a in info['angles']]
            print(f"  {name}: {info['description']}")
            print(f"    关节角度: {angles_str}")
    
    def print_motion_sequences(self):
        """打印运动序列"""
        print("\n🎬 可用运动序列:")
        for name, sequence in self.motion_sequences.items():
            print(f"  {name}:")
            for i, (pos_name, duration) in enumerate(sequence):
                print(f"    {i+1}. {pos_name} ({duration}s)")
    
    async def execute_motion_sequence(self, sequence_name):
        """执行运动序列"""
        if sequence_name not in self.motion_sequences:
            print(f"❌ 未找到运动序列: {sequence_name}")
            return False
        
        sequence = self.motion_sequences[sequence_name]
        print(f"\n🎬 开始执行运动序列: {sequence_name}")
        print(f"总共 {len(sequence)} 个动作")
        
        for i, (pos_name, duration) in enumerate(sequence):
            if pos_name not in self.preset_positions:
                print(f"❌ 预设位置 {pos_name} 不存在")
                continue
                
            print(f"\n[{i+1}/{len(sequence)}] 移动到: {pos_name} ({duration}s)")
            angles = self.preset_positions[pos_name]['angles']
            
            if await self.send_joint_trajectory(angles, duration):
                # 等待动作完成，留出一点缓冲时间
                await asyncio.sleep(duration + 0.5)
            else:
                print(f"❌ 动作 {pos_name} 执行失败")
                return False
        
        print("✅ 运动序列执行完成")
        return True
    
    async def command_line_interface(self):
        """命令行界面"""
        print("\n🎮 UR5e 高级控制器 - 命令模式")
        print("=" * 50)
        print("可用命令:")
        print("  go <preset_name> [duration]  - 移动到预设位置")
        print("  seq <sequence_name>          - 执行运动序列") 
        print("  pos                          - 显示当前关节位置")
        print("  list                         - 显示所有预设位置")
        print("  sequences                    - 显示所有运动序列")
        print("  manual <j1> <j2> <j3> <j4> <j5> <j6> [duration] - 手动关节控制")
        print("  home                         - 回到初始位置")
        print("  safe                         - 移动到安全位置")
        print("  help                         - 显示帮助")
        print("  exit                         - 退出")
        print()
        
        while True:
            try:
                cmd = input("ur5e> ").strip().split()
                if not cmd:
                    continue
                
                command = cmd[0].lower()
                
                if command in ['exit', 'quit', 'q']:
                    print("👋 退出控制器")
                    break
                elif command == 'help':
                    await self.show_help()
                elif command == 'pos':
                    self.print_current_positions()
                elif command == 'list':
                    self.print_preset_positions()
                elif command == 'sequences':
                    self.print_motion_sequences()
                elif command == 'go':
                    await self.cmd_go(cmd[1:])
                elif command == 'seq':
                    await self.cmd_sequence(cmd[1:])
                elif command == 'manual':
                    await self.cmd_manual(cmd[1:])
                elif command == 'home':
                    await self.send_joint_trajectory(self.preset_positions['home']['angles'], 3.0)
                    print("✓ 返回初始位置")
                elif command == 'safe':
                    await self.send_joint_trajectory(self.preset_positions['safe']['angles'], 2.0)
                    print("✓ 移动到安全位置")
                else:
                    print(f"❌ 未知命令: {command}，输入 'help' 查看帮助")
                    
            except KeyboardInterrupt:
                print("\n👋 退出控制器")
                break
            except Exception as e:
                print(f"❌ 出错: {e}")
    
    async def show_help(self):
        """显示详细帮助"""
        print("""
🎮 UR5e 高级控制器帮助

基础命令:
  pos                     - 显示当前关节角度
  list                    - 显示所有预设位置
  sequences               - 显示所有运动序列
  
移动命令:
  go <位置名> [时间]        - 移动到指定预设位置
    示例: go home
    示例: go pick1 4.0
  
  manual <6个角度> [时间]   - 手动控制关节角度
    示例: manual 0 -1.57 0 -1.57 0 0
    
运动序列:
  seq <序列名>             - 执行预设运动序列
    示例: seq demo_cycle
    示例: seq inspect_positions
    
快捷命令:
  home                    - 回到初始位置
  safe                    - 移动到安全位置
  
其他:
  help                    - 显示此帮助
  exit                    - 退出程序
""")
    
    async def cmd_go(self, args):
        """处理go命令"""
        if not args:
            print("❌ 请指定目标位置")
            return
        
        pos_name = args[0]
        duration = float(args[1]) if len(args) > 1 else 3.0
        
        if pos_name in self.preset_positions:
            angles = self.preset_positions[pos_name]['angles']
            desc = self.preset_positions[pos_name]['description']
            print(f"移动到: {desc} ({duration}s)")
            await self.send_joint_trajectory(angles, duration)
        else:
            print(f"❌ 预设位置 '{pos_name}' 不存在")
            print("可用位置:", list(self.preset_positions.keys()))
    
    async def cmd_sequence(self, args):
        """处理seq命令"""
        if not args:
            print("❌ 请指定运动序列名称")
            return
        
        seq_name = args[0]
        await self.execute_motion_sequence(seq_name)
    
    async def cmd_manual(self, args):
        """处理manual命令"""
        if len(args) < 6:
            print("❌ 需要6个关节角度值")
            return
        
        try:
            angles = [float(x) for x in args[:6]]
            duration = float(args[6]) if len(args) > 6 else 3.0
            
            print(f"手动控制: {[f'{a:.3f}' for a in angles]} ({duration}s)")
            await self.send_joint_trajectory(angles, duration)
        except ValueError:
            print("❌ 角度值必须是数字")

async def main():
    """主函数"""
    # 检查命令行参数
    if len(sys.argv) > 1 and sys.argv[1] == '--help':
        print("""
UR5e 高级控制器

用法:
  python3 ur5e_advanced_controller.py        - 启动交互式控制器
  python3 ur5e_advanced_controller.py --help - 显示此帮助
        """)
        return
    
    controller = UR5eAdvancedController()
    
    print("🤖 UR5e 高级关节控制器")
    print("=" * 50)
    
    if not await controller.connect():
        return
    
    # 启动关节状态监听
    listen_task = asyncio.create_task(controller.listen_for_joint_states())
    
    # 等待关节状态更新
    await asyncio.sleep(2)
    
    try:
        await controller.command_line_interface()
    except KeyboardInterrupt:
        print("\n👋 程序已退出")
    finally:
        listen_task.cancel()
        if controller.websocket:
            await controller.websocket.close()

if __name__ == "__main__":
    asyncio.run(main())
