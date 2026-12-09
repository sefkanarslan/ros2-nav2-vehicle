#!/usr/bin/env python3
"""
autonomous_vehicle_bringup.launch.py

TurtleBot3 Waffle simülasyonu üzerinde:
  1) Gazebo dünyasını başlatır (opsiyonel, use_sim_gazebo:=false ile kapatılabilir)
  2) robot_localization EKF node'unu başlatır (odom + imu -> /odometry/filtered)
  3) slam_toolbox'ı online-async modda başlatır (map->odom TF + /map)
  4) Nav2 navigasyon stack'ini başlatır (amcl/map_server YOK, SLAM haritasını kullanır)
  5) RViz2'yi bu paketin özel görünüm dosyasıyla açar

Kullanım:
  ros2 launch autonomous_vehicle autonomous_vehicle_bringup.launch.py

Argümanlar:
  use_sim_gazebo (default: true)   - Gazebo simülasyonunu bu launch içinden başlat
  use_rviz        (default: true)   - RViz2'yi başlat
  world           (default: turtlebot3_world.launch.py içindeki varsayılan dünya)
"""

import os

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    GroupAction,
)
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch_ros.actions import Node


def generate_launch_description():
    pkg_av = get_package_share_directory('autonomous_vehicle')
    pkg_slam_toolbox = get_package_share_directory('slam_toolbox')
    pkg_nav2_bringup = get_package_share_directory('nav2_bringup')

    ekf_config = os.path.join(pkg_av, 'config', 'ekf.yaml')
    slam_config = os.path.join(pkg_av, 'config', 'slam_toolbox_params.yaml')
    nav2_params = os.path.join(pkg_av, 'config', 'nav2_params.yaml')
    rviz_config = os.path.join(pkg_av, 'rviz', 'autonomous_vehicle.rviz')

    use_sim_gazebo = LaunchConfiguration('use_sim_gazebo')
    use_rviz = LaunchConfiguration('use_rviz')
    use_sim_time = LaunchConfiguration('use_sim_time')
    headless = LaunchConfiguration('headless')
    gazebo_gui = LaunchConfiguration('gazebo_gui')

    declare_use_sim_gazebo = DeclareLaunchArgument(
        'use_sim_gazebo', default_value='true',
        description='Bu launch icinden TurtleBot3 Gazebo dunyasini baslat'
    )
    declare_use_rviz = DeclareLaunchArgument(
        'use_rviz', default_value='true',
        description='RViz2 baslat'
    )
    declare_use_sim_time = DeclareLaunchArgument(
        'use_sim_time', default_value='true',
        description='Simulasyon saatini kullan (Gazebo icin true, gercek robotta false)'
    )
    declare_headless = DeclareLaunchArgument(
        'headless', default_value='True',
        description='Gazebo sunucusunu headless (gzclient olmadan) baslat - WSL2 icin onerilir'
    )
    declare_gazebo_gui = DeclareLaunchArgument(
        'gazebo_gui', default_value='False',
        description='Gazebo gzclient GUI penceresini ac/kapat'
    )

    # --- 1) Gazebo Simulasyonu (opsiyonel) ---
    tb3 = FindPackageShare('turtlebot3_gazebo')
    gazebo = FindPackageShare('gazebo_ros')
    declare_world = DeclareLaunchArgument(
        'world', default_value=PathJoinSubstitution([tb3, 'worlds', 'turtlebot3_world.world'])
    )

    def include(package, filename, **arguments):
        path = PathJoinSubstitution([package, 'launch', filename])
        return IncludeLaunchDescription(
            PythonLaunchDescriptionSource(path), launch_arguments=arguments.items()
        )

    gazebo_launch = GroupAction(condition=IfCondition(use_sim_gazebo), actions=[
        declare_world,
        include(gazebo, 'gzserver.launch.py', world=LaunchConfiguration('world')),
        GroupAction(condition=UnlessCondition(headless), actions=[
            GroupAction(condition=IfCondition(gazebo_gui), actions=[
                include(gazebo, 'gzclient.launch.py')
            ])
        ]),
        include(tb3, 'robot_state_publisher.launch.py', use_sim_time=use_sim_time),
        include(tb3, 'spawn_turtlebot3.launch.py',
                x_pose=LaunchConfiguration('x_pose', default='-2.0'),
                y_pose=LaunchConfiguration('y_pose', default='-0.5')),
    ])

    # --- 2) EKF Sensor Fuzyonu (robot_localization) ---
    ekf_node = Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_filter_node',
        output='screen',
        parameters=[ekf_config, {'use_sim_time': use_sim_time}],
    )

    # --- 3) SLAM (slam_toolbox, online async) ---
    slam_toolbox_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_slam_toolbox, 'launch', 'online_async_launch.py')
        ),
        launch_arguments={
            'slam_params_file': slam_config,
            'use_sim_time': use_sim_time,
        }.items(),
    )

    # --- 4) Nav2 (amcl/map_server olmadan - SLAM haritasini kullanir) ---
    nav2_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_nav2_bringup, 'launch', 'navigation_launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'params_file': nav2_params,
            'autostart': 'true',
        }.items(),
    )

    # --- 5) RViz2 ---
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_config],
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(use_rviz),
    )

    return LaunchDescription([
        declare_use_sim_gazebo,
        declare_use_rviz,
        declare_use_sim_time,
        declare_headless,
        declare_gazebo_gui,
        gazebo_launch,
        ekf_node,
        slam_toolbox_launch,
        nav2_launch,
        rviz_node,
    ])
