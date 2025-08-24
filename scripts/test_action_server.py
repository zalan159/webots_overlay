#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from control_msgs.action import FollowJointTrajectory

class TestActionServer(Node):
    def __init__(self):
        super().__init__('test_action_server')
        
        self.arm_action_client = ActionClient(
            self, 
            FollowJointTrajectory, 
            '/ur5e/ur_joint_trajectory_controller/follow_joint_trajectory'
        )
        
        self.get_logger().info("测试 action server 连接...")
        self.test_connection()
    
    def test_connection(self):
        self.get_logger().info("等待 action server...")
        if self.arm_action_client.wait_for_server(timeout_sec=10.0):
            self.get_logger().info("✓ Action server 连接成功!")
        else:
            self.get_logger().error("✗ Action server 连接失败!")
            
        # 列出可用的 actions
        try:
            self.get_logger().info("正在列出可用的 actions...")
            # 我们可以手动检查
        except Exception as e:
            self.get_logger().error(f"检查 actions 时出错: {e}")

def main():
    rclpy.init()
    node = TestActionServer()
    
    try:
        rclpy.spin_once(node, timeout_sec=15.0)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
