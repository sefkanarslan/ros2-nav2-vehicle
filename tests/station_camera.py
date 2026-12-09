"""Sample five distinct Waffle camera timestamps per sign in the running warehouse."""
import base64
from pathlib import Path
import sys
import time
import zlib

import rclpy
from cv_bridge import CvBridge
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'stations'))
from panel import install_panel
from vision import crop_digit


def main():
    rclpy.init()
    node = rclpy.create_node('sample_warehouse_panels')
    latest = []
    bridge = CvBridge()

    def receive(msg):
        latest[:] = [msg]

    node.create_subscription(Image, '/camera/image_raw', receive, qos_profile_sensor_data)
    for index, label in enumerate(('1', 'blank', '2', 'blank')):
        install_panel(node, label, .65, 0., .15)
        # Drain frames from before Gazebo inserted the new visual.
        deadline = time.monotonic()+3
        while time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.1)
        stamp = None
        count = 0
        deadline = time.monotonic()+30
        while count < 5 and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=.2)
            if not latest or latest[0].header.stamp == stamp:
                continue
            stamp = latest[0].header.stamp
            frame = bridge.imgmsg_to_cv2(latest[0], 'bgr8')
            rect, crop = crop_digit(frame)
            if count == 0 and rect is None:
                import cv2
                thumb = cv2.resize(frame, (160, 90))
                print('CAMDEBUG', index, base64.b64encode(cv2.imencode('.jpg', thumb)[1]).decode(), flush=True)
            inp = base64.b64encode(zlib.compress(crop.tobytes())).decode() if crop is not None else '-'
            print('WAFFLE', index, label, count, bool(rect), inp, flush=True)
            if rect is None or (crop is None) != (label == 'blank'):
                raise RuntimeError(f'Unexpected panel segmentation for {label}')
            count += 1
        if count != 5:
            raise RuntimeError('Expected five unique Waffle camera timestamps')
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
