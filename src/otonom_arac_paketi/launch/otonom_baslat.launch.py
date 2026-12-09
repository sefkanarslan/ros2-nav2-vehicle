import os
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration
from ament_index_python.packages import get_package_share_directory

def generate_launch_description():
    use_sim_time = LaunchConfiguration('use_sim_time', default='true')
    
    pkg_dir = get_package_share_directory('otonom_arac_paketi')
    ekf_config_path = os.path.join(pkg_dir, 'config', 'ekf.yaml')
    
    # Nav2 bringup paketinin dizini
    nav2_bringup_dir = get_package_share_directory('nav2_bringup')

    # 1. EKF Düğümü (Odometri filtresi)
    ekf_node = Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_filter_node',
        output='screen',
        parameters=[ekf_config_path, {'use_sim_time': use_sim_time}]
    )

    # 2. SLAM Toolbox Düğümü (Anlık haritalama)
    slam_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[{'use_sim_time': use_sim_time}]
    )

    # 3. Nav2 (Navigation2) Otonom Sürüş Yönlendirme Modülü
    nav2_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_dir, 'launch', 'navigation_launch.py')
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            # Özel nav2 parametre dosyanız varsa buraya ekleyebilirsiniz:
            # 'params_file': os.path.join(pkg_dir, 'config', 'nav2_params.yaml')
        }.items()
    )

    return LaunchDescription([
        ekf_node,
        slam_node,
        nav2_launch
    ])