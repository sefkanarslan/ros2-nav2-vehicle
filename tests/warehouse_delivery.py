"""Deliver to the far side of the crate. Start with a fresh warehouse simulation."""
import math
import time

import rclpy
from action_msgs.msg import GoalStatus
from lifecycle_msgs.srv import GetState
from nav2_msgs.action import NavigateToPose
from nav_msgs.msg import Odometry
from rclpy.action import ActionClient
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformException, TransformListener


def main():
    rclpy.init()
    node = rclpy.create_node('warehouse_delivery')
    tf = Buffer()
    listener = TransformListener(tf, node)
    samples = []
    front_ranges = []
    client = ActionClient(node, NavigateToPose, 'navigate_to_pose')

    def record_odom(msg):
        p = msg.pose.pose.position
        samples.append((p.x, p.y))

    def record_scan(msg):
        front_ranges[:] = [r for i, r in enumerate(msg.ranges)
                           if abs(math.remainder(msg.angle_min + i*msg.angle_increment,
                                                 2*math.pi)) < 0.04 and math.isfinite(r)]

    node.create_subscription(Odometry, '/odom', record_odom, qos_profile_sensor_data)
    node.create_subscription(LaserScan, '/scan', record_scan, qos_profile_sensor_data)

    def wait(check, seconds, label):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.1)
            result = check()
            if result:
                return result
        raise RuntimeError('Timed out waiting for ' + label)

    def pose():
        try:
            return tf.lookup_transform('map', 'base_footprint', Time()).transform
        except TransformException:
            return None

    active = node.create_client(GetState, '/bt_navigator/get_state')
    wait(active.service_is_ready, 120, 'navigator lifecycle')
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        state = active.call_async(GetState.Request())
        wait(state.done, 10, 'navigator state')
        if state.result().current_state.label == 'active':
            break
        time.sleep(0.3)
    else:
        raise RuntimeError('Navigator did not activate')
    start = wait(lambda: samples and front_ranges and client.server_is_ready() and pose(),
                 90, 'odometry, laser and map transform')
    if math.hypot(*samples[-1]) > 0.12 or not 0.6 < min(front_ranges) < 1.15:
        raise RuntimeError('Expected the marked spawn facing the warehouse crate')

    goal = NavigateToPose.Goal()
    goal.pose.header.frame_id = 'map'
    q = start.rotation
    yaw = math.atan2(2*(q.w*q.z+q.x*q.y), 1-2*(q.y*q.y+q.z*q.z))
    goal.pose.pose.position.x = start.translation.x + 2.15 * math.cos(yaw)
    goal.pose.pose.position.y = start.translation.y + 2.15 * math.sin(yaw)
    goal.pose.pose.orientation = q
    sent = client.send_goal_async(goal)
    wait(sent.done, 15, 'goal acknowledgement')
    handle = sent.result()
    if not handle.accepted:
        raise RuntimeError('Delivery goal rejected')
    future = handle.get_result_async()
    started = time.monotonic()
    try:
        wait(future.done, 180, 'delivery')
    except RuntimeError:
        cancel = handle.cancel_goal_async()
        wait(cancel.done, 8, 'cancellation')
        raise

    end = wait(pose, 5, 'final pose')
    error = math.hypot(end.translation.x-goal.pose.pose.position.x,
                       end.translation.y-goal.pose.pose.position.y)
    # Axis-aligned crate bounds from warehouse.world, evaluated in spawn odometry.
    clearance = min(math.hypot(max(.84-x, 0., x-1.26), max(-.12-y, 0., y-.36))
                    for x, y in samples)
    along_crate = [abs(y) for x, y in samples if .84 <= x <= 1.26]
    length = sum(math.dist(a, b) for a, b in zip(samples, samples[1:]))
    status = future.result().status
    print(f'status={status} goal_error={error:.3f}m path={length:.3f}m '
          f'crate_center_clearance={clearance:.3f}m '
          f'lateral_offset={max(along_crate, default=0):.3f}m '
          f'elapsed_wall={time.monotonic()-started:.1f}s', flush=True)
    if (status != GoalStatus.STATUS_SUCCEEDED or error > .20 or clearance < .20
            or not along_crate or samples[-1][0] < 1.8):
        raise RuntimeError('Warehouse delivery criteria failed')
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
