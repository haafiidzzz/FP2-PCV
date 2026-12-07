"""Output 1: rectify stereo video and inspect corresponding image rows."""
import argparse
from pathlib import Path

import cv2

from stereo_common import CALIBRATION_FILE, StereoCalibration, StereoProcessor, draw_rectification


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--left", type=Path, required=True)
    parser.add_argument("--right", type=Path, required=True)
    parser.add_argument("--calibration", type=Path, default=CALIBRATION_FILE)
    args = parser.parse_args()
    calibration = StereoCalibration.read(args.calibration)
    processor = StereoProcessor(calibration)
    left = cv2.VideoCapture(str(args.left)); right = cv2.VideoCapture(str(args.right))
    points = {"left": None, "right": None}
    def click(event, x, y, flags, _):
        if event == cv2.EVENT_LBUTTONDOWN:
            w = calibration.image_size[0]
            points["left" if x < w else "right"] = (x, y) if x < w else (x-w, y)
        elif event == cv2.EVENT_RBUTTONDOWN:
            points.update(left=None, right=None)
    cv2.namedWindow("Rectification - click same feature in both views")
    cv2.setMouseCallback("Rectification - click same feature in both views", click)
    try:
        while left.isOpened() and right.isOpened():
            ok_l, frame_l = left.read(); ok_r, frame_r = right.read()
            if not ok_l or not ok_r:
                left.set(cv2.CAP_PROP_POS_FRAMES, 0); right.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue
            rect_l, rect_r = processor.rectify(frame_l, frame_r)
            cv2.imshow("Rectification - click same feature in both views", draw_rectification(rect_l, rect_r, points))
            key = cv2.waitKey(1) & 0xff
            if key in (ord("q"), 27):
                break
    finally:
        left.release(); right.release(); cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
