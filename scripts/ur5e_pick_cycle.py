#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from sensor_msgs.msg import JointState
from geometry_msgs.msg import PoseStamped, Pose, Point, Quaternion
from std_msgs.msg import Int32, String, Header
from builtin_interfaces.msg import Duration
import time
import math

class UR5ePickCycle(Node):
    def __init__(self):
        super().__init__('ur5e_pick_cycle')
        
        # Action client for arm trajectory control
        self.arm_action_client = ActionClient(
            self, 
            FollowJointTrajectory, 
            '/ur5e/ur_joint_trajectory_controller/follow_joint_trajectory'
        )
        
        # Gripper control - currently simulated
        self.has_gripper = False
        self.get_logger().info("Using simulated gripper actions")
        
        # Joint state subscriber
        self.joint_state_sub = self.create_subscription(
            JointState,
            '/ur5e/joint_states',
            self.joint_state_callback,
            10
        )
        
        # Publishers for status information
        self.current_target_pub = self.create_publisher(
            Int32,
            '/ur5e/current_target_point',
            10
        )
        
        self.task_status_pub = self.create_publisher(
            String,
            '/ur5e/task_status',
            10
        )
        
        self.end_effector_pose_pub = self.create_publisher(
            PoseStamped,
            '/ur5e/end_effector_pose',
            10
        )
        
        self.current_joint_positions = None
        self.joint_names = [
            'shoulder_pan_joint', 'shoulder_lift_joint', 'elbow_joint',
            'wrist_1_joint', 'wrist_2_joint', 'wrist_3_joint'
        ]
        
        # Gripper joint names (3-finger Robotiq gripper)
        self.gripper_joint_names = [
            'palm_finger_1_joint', 'finger_1_joint_1', 'finger_1_joint_2', 'finger_1_joint_3',
            'palm_finger_2_joint', 'finger_2_joint_1', 'finger_2_joint_2', 'finger_2_joint_3',
            'finger_middle_joint_1', 'finger_middle_joint_2', 'finger_middle_joint_3'
        ]
        
        # 定义三个抓取点位 (joint angles in radians)
        self.pick_positions = [
            # Position 1: 左侧抓取点
            [0.8, -1.0, 0.8, -1.3, 1.57, 0.0],
            # Position 2: 中央抓取点  
            [0.0, -1.2, 1.0, -1.0, 1.57, 0.0],
            # Position 3: 右侧抓取点
            [-0.8, -1.0, 0.8, -1.3, 1.57, 0.0]
        ]
        
        # 中间过渡位置（避免碰撞）
        self.transition_position = [0.0, -0.5, 0.3, -1.2, 1.57, 0.0]
        
        self.current_position_index = 0
        self.cycle_count = 0
        
        # 等待action server
        self.get_logger().info("等待 action servers...")
        self.arm_action_client.wait_for_server()
        if self.has_gripper:
            self.gripper_action_client.wait_for_server()
        
        # 启动循环
        self.timer = self.create_timer(1.0, self.check_ready)
        
    def joint_state_callback(self, msg):
        if len(msg.name) >= 6:
            # 提取arm joint positions
            arm_positions = []
            for joint_name in self.joint_names:
                if joint_name in msg.name:
                    idx = msg.name.index(joint_name)
                    arm_positions.append(msg.position[idx])
            if len(arm_positions) == 6:
                self.current_joint_positions = arm_positions
                # 计算并发布末端执行器位置
                self.publish_end_effector_pose(arm_positions)
    
    def check_ready(self):
        if self.current_joint_positions is not None:
            self.timer.cancel()
            self.get_logger().info("开始 UR5e 循环抓取任务")
            self.start_cycle()

    def publish_end_effector_pose(self, joint_positions):
        """计算并发布末端执行器位置 (简化的正向运动学)"""
        if len(joint_positions) != 6:
            return
            
        # UR5e 简化的 DH 参数 (近似值)
        # 这是一个简化的正向运动学计算
        
        # 基础位置 (相对于机器人基座)
        base_height = 0.6  # 机器人安装高度
        
        # 简化计算：仅考虑主要关节的影响
        shoulder_pan = joint_positions[0]
        shoulder_lift = joint_positions[1] 
        elbow = joint_positions[2]
        
        # 近似的连杆长度 (米)
        upper_arm_length = 0.425
        forearm_length = 0.392
        
        # 简化的正向运动学计算
        arm_extension = (upper_arm_length * math.cos(shoulder_lift) + 
                        forearm_length * math.cos(shoulder_lift + elbow))
        
        x = arm_extension * math.cos(shoulder_pan)
        y = arm_extension * math.sin(shoulder_pan)
        z = (base_height + 
             upper_arm_length * math.sin(shoulder_lift) + 
             forearm_length * math.sin(shoulder_lift + elbow))
        
        # 创建 PoseStamped 消息
        pose_msg = PoseStamped()
        pose_msg.header.stamp = self.get_clock().now().to_msg()
        pose_msg.header.frame_id = "base_link"
        
        pose_msg.pose.position.x = x
        pose_msg.pose.position.y = y
        pose_msg.pose.position.z = z
        
        # 简化的姿态计算
        pose_msg.pose.orientation.x = 0.0
        pose_msg.pose.orientation.y = 0.0
        pose_msg.pose.orientation.z = math.sin(shoulder_pan / 2)
        pose_msg.pose.orientation.w = math.cos(shoulder_pan / 2)
        
        self.end_effector_pose_pub.publish(pose_msg)

    def publish_current_status(self, target_point, task_status):
        """发布当前状态信息"""
        # 发布当前目标点
        target_msg = Int32()
        target_msg.data = target_point + 1  # 1-indexed for display
        self.current_target_pub.publish(target_msg)
        
        # 发布任务状态
        status_msg = String()
        status_msg.data = task_status
        self.task_status_pub.publish(status_msg)
        
        self.get_logger().info(f"状态更新: 目标点={target_point + 1}, 任务={task_status}")
    
    def start_cycle(self):
        self.cycle_count += 1
        self.get_logger().info(f"=== 开始第 {self.cycle_count} 轮循环 ===")
        
        # 先移动到过渡位置
        self.move_to_transition()
    
    def move_to_transition(self):
        self.get_logger().info("移动到过渡位置...")
        self.publish_current_status(self.current_position_index, "移动到过渡位置")
        self.move_arm(self.transition_position, 3.0, self.move_to_pick_position)
    
    def move_to_pick_position(self):
        position = self.pick_positions[self.current_position_index]
        self.get_logger().info(f"移动到抓取位置 {self.current_position_index + 1}")
        self.publish_current_status(self.current_position_index, f"移动到抓取位置 {self.current_position_index + 1}")
        self.move_arm(position, 4.0, self.execute_pick_sequence)
    
    def execute_pick_sequence(self):
        self.get_logger().info(f"在位置 {self.current_position_index + 1} 执行抓取动作")
        self.publish_current_status(self.current_position_index, f"抓取序列开始 - 位置 {self.current_position_index + 1}")
        
        # 打开夹爪
        self.open_gripper()
        time.sleep(1.0)
        
        # 模拟向下移动（接近物体）
        approach_position = self.pick_positions[self.current_position_index].copy()
        approach_position[1] += 0.2  # shoulder_lift向下一点
        self.move_arm(approach_position, 2.0, self.grasp_object)
    
    def grasp_object(self):
        self.get_logger().info("夹取物体...")
        self.publish_current_status(self.current_position_index, f"夹取物体 - 位置 {self.current_position_index + 1}")
        
        # 关闭夹爪
        self.close_gripper()
        time.sleep(1.5)
        
        # 向上抬起
        lift_position = self.pick_positions[self.current_position_index].copy()
        self.move_arm(lift_position, 2.0, self.place_object)
    
    def place_object(self):
        self.get_logger().info("放置物体...")
        
        # 移动到稍高位置
        place_position = self.pick_positions[self.current_position_index].copy()
        place_position[1] -= 0.1  # 稍微抬高
        self.move_arm(place_position, 2.0, self.release_object)
    
    def release_object(self):
        self.get_logger().info("释放物体...")
        
        # 打开夹爪
        self.open_gripper()
        time.sleep(1.0)
        
        # 移动到下一个位置
        self.current_position_index = (self.current_position_index + 1) % len(self.pick_positions)
        
        if self.current_position_index == 0:
            # 完成一轮循环，等待一下再开始下一轮
            self.get_logger().info(f"完成第 {self.cycle_count} 轮循环，2秒后开始下一轮")
            self.timer = self.create_timer(2.0, self.start_next_cycle)
        else:
            # 移动到下一个抓取位置
            self.move_to_pick_position()
    
    def start_next_cycle(self):
        self.timer.cancel()
        self.start_cycle()
    
    def move_arm(self, target_positions, duration_sec, callback=None):
        """移动机械臂到目标位置"""
        goal_msg = FollowJointTrajectory.Goal()
        
        trajectory = JointTrajectory()
        trajectory.joint_names = self.joint_names
        
        point = JointTrajectoryPoint()
        point.positions = target_positions
        point.time_from_start = Duration(sec=int(duration_sec), nanosec=int((duration_sec % 1) * 1e9))
        
        trajectory.points = [point]
        goal_msg.trajectory = trajectory
        
        future = self.arm_action_client.send_goal_async(goal_msg)
        if callback:
            future.add_done_callback(lambda f: self.arm_goal_callback(f, callback))
    
    def arm_goal_callback(self, future, callback):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().error("机械臂运动目标被拒绝")
            return
        
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(lambda f: callback() if callback else None)
    
    def open_gripper(self):
        """打开夹爪"""
        if self.has_gripper:
            self._move_gripper([0.0] * len(self.gripper_joint_names))  # 全部关节归零（打开）
        else:
            self.get_logger().info("模拟打开夹爪")
    
    def close_gripper(self):
        """关闭夹爪"""
        if self.has_gripper:
            # 设置夹爪关节到关闭位置
            close_positions = [
                0.1, 0.7, 0.5, -0.7,  # finger_1
                -0.1, 0.7, 0.5, -0.7,  # finger_2  
                0.7, 0.5, -0.7         # finger_middle
            ]
            self._move_gripper(close_positions)
        else:
            self.get_logger().info("模拟关闭夹爪")
    
    def _move_gripper(self, positions):
        """移动夹爪到指定位置"""
        goal_msg = FollowJointTrajectory.Goal()
        
        trajectory = JointTrajectory()
        trajectory.joint_names = self.gripper_joint_names
        
        point = JointTrajectoryPoint()
        point.positions = positions
        point.time_from_start = Duration(sec=1, nanosec=0)
        
        trajectory.points = [point]
        goal_msg.trajectory = trajectory
        
        self.gripper_action_client.send_goal_async(goal_msg)


def main(args=None):
    rclpy.init(args=args)
    
    node = UR5ePickCycle()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("循环抓取任务已停止")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
