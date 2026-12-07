"""Output 2: show the stereo heatmap and selected-pixel 3D coordinates."""
import argparse
from pathlib import Path

import cv2

from stereo_common import (
    CALIBRATION_FILE, StereoCalibration, StereoProcessor, draw_info_panel, point_at,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--left", type=Path, required=True)
    parser.add_argument("--right", type=Path, required=True)
    parser.add_argument("--calibration", type=Path, default=CALIBRATION_FILE)
    args = parser.parse_args()
    processor = StereoProcessor(StereoCalibration.read(args.calibration))
    left = cv2.VideoCapture(str(args.left)); right = cv2.VideoCapture(str(args.right))
    paused = False; current = None; selected = None; pending = None; point_lines = ["Piksel: belum dipilih", "X: -    Y: -    Z: -"]
    def click(event, x, y, flags, _):
        nonlocal selected, pending
        if event == cv2.EVENT_LBUTTONDOWN:
            selected = pending = (x, y)
        elif event == cv2.EVENT_RBUTTONDOWN:
            selected = pending = None
    cv2.namedWindow("Rectified left - select point"); cv2.namedWindow("Disparity heatmap")
    cv2.setMouseCallback("Rectified left - select point", click)
    try:
        while left.isOpened() and right.isOpened():
            if not paused or current is None:
                ok_l, frame_l = left.read(); ok_r, frame_r = right.read()
                if not ok_l or not ok_r:
                    left.set(cv2.CAP_PROP_POS_FRAMES, 0); right.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    continue
                current = processor.process(frame_l, frame_r)
            if pending is not None:
                xyz = point_at(current, pending); pending = None
                if xyz is None:
                    point_lines = [f"PIKSEL: ({selected[0]}, {selected[1]})", "X: tidak valid    Y: tidak valid    Z: tidak valid"]
                    print(f"Pixel {selected}: no valid stereo depth")
                else:
                    point_lines = [
                        f"PIKSEL: ({selected[0]}, {selected[1]})",
                        f"X: {xyz[0]:.3f} m    Y: {xyz[1]:.3f} m    Z: {xyz[2]:.3f} m",
                    ]
                    print(f"Pixel {selected}: X={xyz[0]:.3f} m, Y={xyz[1]:.3f} m, Z={xyz[2]:.3f} m")
            view = current.left.copy()
            if selected:
                cv2.drawMarker(view, selected, (0, 255, 255), cv2.MARKER_CROSS, 19, 2)
            draw_info_panel(view, ["KOORDINAT 3D TITIK TERPILIH", *point_lines], font_scale=.5, line_height=23)
            heatmap = current.heatmap.copy()
            if selected:
                cv2.drawMarker(heatmap, selected, (255, 255, 255), cv2.MARKER_CROSS, 19, 2)
            draw_info_panel(heatmap, ["HEATMAP STEREO"], font_scale=.5, line_height=23)
            draw_info_panel(view, ["Space: jeda/lanjut | Klik kanan: hapus titik | q: keluar"], y=view.shape[0]-45, font_scale=.45, line_height=22)
            cv2.imshow("Rectified left - select point", view); cv2.imshow("Disparity heatmap", heatmap)
            key = cv2.waitKey(1) & 0xff
            if key in (ord("q"), 27): break
            if key == ord(" "): paused = not paused
    finally:
        left.release(); right.release(); cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
