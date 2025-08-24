#!/usr/bin/env python

import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, TimerAction, ExecuteProcess, IncludeLaunchDescription
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    world = LaunchConfiguration('world')
    start_rosbridge = LaunchConfiguration('start_rosbridge')
    rosbridge_port = LaunchConfiguration('rosbridge_port')
    single_robot = LaunchConfiguration('single_robot')
    package_dir = get_package_share_directory('webots_ros2_universal_robot')

    # Single robot mode (default): only UR5e
    single_world = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(package_dir, 'launch', 'robot_world_launch.py')),
        launch_arguments={'world': world}.items(),
        condition=IfCondition(single_robot)
    )
    single_nodes = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(package_dir, 'launch', 'robot_nodes_launch.py')),
        condition=IfCondition(single_robot)
    )

    # Multi robot mode: UR5e + ABB
    multi_robot = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(package_dir, 'launch', 'multirobot_launch.py')),
        launch_arguments={'world': world}.items(),
        condition=UnlessCondition(single_robot)
    )

    rosbridge_ws = Node(
        package='rosbridge_server',
        executable='rosbridge_websocket',
        output='screen',
        parameters=[{'port': rosbridge_port}],
        condition=IfCondition(start_rosbridge)
    )
    rosapi_node = Node(
        package='rosapi',
        executable='rosapi_node',
        output='screen',
        condition=IfCondition(start_rosbridge)
    )

    # UR5e 循环抓取任务（延迟启动等待控制器就绪）
    ur5e_pick_cycle = TimerAction(
        period=10.0,  # 减少延迟时间
        actions=[
            ExecuteProcess(
                cmd=['python3', '/home/zal/webots_overlay/scripts/ur5e_pick_cycle.py'],
                name='ur5e_pick_cycle',
                output='screen'
            )
        ],
        condition=IfCondition(LaunchConfiguration('enable_pick_cycle'))
    )
    
    # 原始的单次运动（作为备选）
    ur5e_move_once = TimerAction(
        period=8.0,  # 减少延迟
        actions=[
            ExecuteProcess(
                cmd=['ros2', 'topic', 'pub', '--once',
                     '/ur5e/ur_joint_trajectory_controller/joint_trajectory',
                     'trajectory_msgs/msg/JointTrajectory',
                     '{joint_names: [shoulder_pan_joint, shoulder_lift_joint, elbow_joint, wrist_1_joint, wrist_2_joint, wrist_3_joint], points: [{positions: [0.0, -1.2, 1.2, -1.2, 1.2, 0.0], time_from_start: {sec: 3}}]}'],
                output='screen'
            )
        ],
        condition=IfCondition(LaunchConfiguration('enable_simple_move'))
    )
    
    # Action server 测试
    test_action = TimerAction(
        period=8.0,
        actions=[
            ExecuteProcess(
                cmd=['python3', '/home/zal/webots_overlay/scripts/test_action_server.py'],
                name='test_action_server',
                output='screen'
            )
        ],
        condition=IfCondition(LaunchConfiguration('test_action_server'))
    )

    return LaunchDescription([
        DeclareLaunchArgument('world', default_value='universal_robot.wbt'),
        DeclareLaunchArgument('start_rosbridge', default_value='false'),
        DeclareLaunchArgument('rosbridge_port', default_value='9090'),
        DeclareLaunchArgument('single_robot', default_value='true'),
        DeclareLaunchArgument('enable_pick_cycle', default_value='false'),
        DeclareLaunchArgument('enable_simple_move', default_value='false'),
        DeclareLaunchArgument('test_action_server', default_value='false'),
        
        single_world,
        single_nodes,
        multi_robot,
        
        rosapi_node,
        rosbridge_ws,
        ur5e_pick_cycle,
        ur5e_move_once,
        test_action
    ])