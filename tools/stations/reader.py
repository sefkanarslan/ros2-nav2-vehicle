"""Read marked station panels. Publishes perception only."""
import argparse
import json

import cv2
import numpy as np
import onnxruntime as ort
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import String

from vision import StableReading, crop_digit


class Reader(Node):
    def __init__(self, model, topic):
        super().__init__('station_reader')
        self.session = ort.InferenceSession(model, providers=['CPUExecutionProvider'])
        self.input = self.session.get_inputs()[0].name
        self.bridge = CvBridge()
        self.stable = StableReading()
        self.results = self.create_publisher(String, '/station/reading', 10)
        self.images = self.create_publisher(Image, '/station/annotated', 1)
        self.create_subscription(Image, topic, self.process, qos_profile_sensor_data)

    def process(self, msg):
        frame = self.bridge.imgmsg_to_cv2(msg, 'bgr8').copy()
        rect, crop = crop_digit(frame)
        digit, confidence = None, 0.
        if crop is not None:
            tensor = crop.astype(np.float32)[None, None]/255.
            logits = self.session.run(None, {self.input: tensor})[0][0]
            exp = np.exp(logits-logits.max())
            digit, confidence = int(logits.argmax()), float(exp.max()/exp.sum())
        station = self.stable.update(digit, confidence)
        state = ('no_panel' if rect is None else 'blank' if crop is None else
                 'confirmed' if station is not None else 'unconfirmed')
        data = dict(state=state, station=station, prediction=digit, confidence=round(confidence, 4))
        self.results.publish(String(data=json.dumps(data)))
        if self.images.get_subscription_count():
            if rect is not None:
                x, y, w, h = rect
                cv2.rectangle(frame, (x, y), (x+w-1, y+h-1), (0, 255, 255), 2)
            cv2.putText(frame, f'{state} {station or ""}', (8, 24), cv2.FONT_HERSHEY_SIMPLEX,
                        .65, (0, 200, 255), 2)
            image = self.bridge.cv2_to_imgmsg(frame, 'bgr8')
            image.header = msg.header
            self.images.publish(image)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', required=True)
    parser.add_argument('--topic', default='/camera/image_raw')
    args = parser.parse_args()
    rclpy.init()
    node = Reader(args.model, args.topic)
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
