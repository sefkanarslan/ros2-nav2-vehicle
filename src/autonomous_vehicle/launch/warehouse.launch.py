"""Launch the TurtleBot3 warehouse from its marked starting position."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    share = get_package_share_directory('autonomous_vehicle')
    bringup = os.path.join(share, 'launch', 'autonomous_vehicle_bringup.launch.py')
    return LaunchDescription([
        SetEnvironmentVariable('TURTLEBOT3_MODEL', 'waffle'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(bringup),
            launch_arguments={
                'world': os.path.join(share, 'worlds', 'warehouse.world'),
                'x_pose': '0.0',
                'y_pose': '0.0',
            }.items(),
        ),
    ])
