"""Find the cyan panel, separate its ink and center it on an MNIST-sized canvas."""
import cv2
import numpy as np


def crop_digit(frame):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    rim = cv2.inRange(hsv, (78, 85, 70), (103, 255, 255))
    candidates, _ = cv2.findContours(rim, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for contour in sorted(candidates, key=cv2.contourArea, reverse=True):
        x, y, w, h = cv2.boundingRect(contour)
        if min(w, h) < 22 or not .7 < w/h < 1.4:
            continue
        # Require a rim enclosing a non-cyan interior.
        border = rim[y:y+h, x:x+w]
        if border[h//4:3*h//4, w//4:3*w//4].mean() > 32:
            continue
        rect = (x, y, w, h)
        dx, dy = round(.105*w), round(.105*h)
        gray = cv2.cvtColor(frame[y+dy:y+h-dy, x+dx:x+w-dx], cv2.COLOR_BGR2GRAY)
        background = np.median(np.concatenate((gray[0], gray[-1], gray[:, 0], gray[:, -1])))
        delta = np.abs(gray.astype(np.float32)-background)
        mask = (delta > 65).astype(np.uint8)*255
        n, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
        if n < 2:
            return rect, None
        i = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
        gx, gy, gw, gh, area = stats[i]
        if area < gray.size*.018 or gh < .25*gray.shape[0]:
            return rect, None
        glyph = (labels[gy:gy+gh, gx:gx+gw] == i).astype(np.uint8)*255
        scale = 20/max(gh, gw)
        dw, dh = max(1, round(gw*scale)), max(1, round(gh*scale))
        scaled = cv2.resize(glyph, (dw, dh), interpolation=cv2.INTER_AREA)
        out = np.zeros((28, 28), np.uint8)
        u, v = (28-dw)//2, (28-dh)//2
        out[v:v+dh, u:u+dw] = scaled
        return rect, out
    return None, None


class StableReading:
    def __init__(self):
        self.previous = None
        self.count = 0

    def update(self, digit, confidence):
        value = digit if digit in (1, 2) and confidence >= .80 else None
        self.count = self.count+1 if value is not None and value == self.previous else int(value is not None)
        self.previous = value
        return value if self.count >= 3 else None
