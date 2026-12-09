"""Exercise the real Nav2 action server against headless Gazebo."""
import math
import time
import rclpy
from action_msgs.msg import GoalStatus
from lifecycle_msgs.srv import GetState
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import Odometry
from rclpy.action import ActionClient
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformException, TransformListener
from rclpy.time import Time


def main():
    rclpy.init()
    node = rclpy.create_node('gazebo_drive_test')
    tf = Buffer()
    listener = TransformListener(tf, node)
    state = {}
    node.create_subscription(Odometry, '/odom', lambda m: state.update(odom=m.pose.pose.position), qos_profile_sensor_data)
    node.create_subscription(LaserScan, '/scan', lambda m: state.update(scan=m), qos_profile_sensor_data)
    client = ActionClient(node, NavigateToPose, 'navigate_to_pose')

    def wait(fn, seconds, description):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
            value = fn()
            if value:
                return value
        raise RuntimeError('Timed out: ' + description)

    def pose():
        try:
            return tf.lookup_transform('map', 'base_footprint', Time()).transform
        except TransformException:
            return None

    lifecycle = node.create_client(GetState, '/bt_navigator/get_state')
    wait(lifecycle.service_is_ready, 120, 'navigator lifecycle service')
    deadline = time.monotonic() + 150
    while time.monotonic() < deadline:
        query = lifecycle.call_async(GetState.Request())
        wait(query.done, 10, 'lifecycle state response')
        if query.result().current_state.label == 'active':
            break
        rclpy.spin_once(node, timeout_sec=0.5)
        time.sleep(0.25)
    else:
        raise RuntimeError('Navigator did not activate')

    start = wait(lambda: state.keys() >= {'scan', 'odom'} and client.server_is_ready() and pose(), 160, 'scan, odom, map TF and NavigateToPose')
    xy0 = state['odom']
    scan = state['scan']
    q = start.rotation
    yaw = math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
    # Prefer a forward corridor with clearance across a 50-degree lidar sector.
    for offset in [0, 45, -45, 90, -90, 135, -135, 180]:
        heading = math.radians(offset)
        sector = [r for i, r in enumerate(scan.ranges)
                  if abs(math.remainder(scan.angle_min + i*scan.angle_increment - heading, 2*math.pi)) < math.radians(25)]
        if sector and all(r > 1.3 for r in sector):
            break
    else:
        raise RuntimeError('No clear one-metre corridor at spawn')
    angle = yaw + heading
    goal = NavigateToPose.Goal()
    goal.pose.header.frame_id = 'map'
    goal.pose.pose.position.x = start.translation.x + math.cos(angle)
    goal.pose.pose.position.y = start.translation.y + math.sin(angle)
    goal.pose.pose.orientation.z = math.sin(angle/2)
    goal.pose.pose.orientation.w = math.cos(angle/2)
    send = client.send_goal_async(goal)
    wait(send.done, 15, 'goal acknowledgement')
    handle = send.result()
    if not handle.accepted:
        raise RuntimeError('Nav2 rejected goal')
    result = handle.get_result_async()
    wait(result.done, 130, 'navigation result')
    end = wait(pose, 5, 'final map TF')
    displacement = math.hypot(state['odom'].x-xy0.x, state['odom'].y-xy0.y)
    error = math.hypot(end.translation.x-goal.pose.pose.position.x, end.translation.y-goal.pose.pose.position.y)
    status = result.result().status
    print(f'Nav2 status={status} odom_displacement={displacement:.3f} m goal_error={error:.3f} m', flush=True)
    if status != GoalStatus.STATUS_SUCCEEDED or displacement < 0.70 or error > 0.20:
        raise RuntimeError('Drive acceptance criteria failed')
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
