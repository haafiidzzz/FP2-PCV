import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np


CALIBRATION_FILE = Path("calibration/stereo_calibration.yaml")
REPORT_FILE = Path("result/measurements.csv")
UNIT_TO_METERS = {"m": 1.0, "cm": 0.01, "mm": 0.001}
MEASUREMENT_KEYS = {
    "h": ("Subject height", "person_height_cm"),
    "l": ("Object length", "object_length_cm"),
    "w": ("Object width", "object_width_cm"),
    "o": ("Object height", "object_height_cm"),
}


@dataclass(frozen=True)
class StereoCalibration:
    image_size: tuple[int, int]
    reprojection_matrix: np.ndarray
    left_map: tuple[np.ndarray, np.ndarray]
    right_map: tuple[np.ndarray, np.ndarray]
    unit_to_meters: float

    @classmethod
    def read(cls, filename: Path, length_unit: str) -> "StereoCalibration":
        if length_unit not in UNIT_TO_METERS:
            raise ValueError(f"Unsupported calibration unit: {length_unit}")
        if not filename.is_file():
            raise FileNotFoundError(f"Calibration file not found: {filename}")

        storage = cv2.FileStorage(str(filename), cv2.FILE_STORAGE_READ)
        if not storage.isOpened():
            raise OSError(f"Could not open calibration file: {filename}")
        try:
            names = (
                "mtx_left",
                "dist_left",
                "mtx_right",
                "dist_right",
                "R1",
                "R2",
                "P1",
                "P2",
                "Q",
                "image_size",
            )
            values = {name: storage.getNode(name).mat() for name in names}
        finally:
            storage.release()

        missing = [name for name, value in values.items() if value is None]
        if missing:
            raise ValueError(
                f"Calibration file is missing required matrices: {', '.join(missing)}"
            )

        width, height = (int(round(value)) for value in values["image_size"].ravel()[:2])
        image_size = (width, height)
        left_map = cv2.initUndistortRectifyMap(
            values["mtx_left"],
            values["dist_left"],
            values["R1"],
            values["P1"],
            image_size,
            cv2.CV_32FC1,
        )
        right_map = cv2.initUndistortRectifyMap(
            values["mtx_right"],
            values["dist_right"],
            values["R2"],
            values["P2"],
            image_size,
            cv2.CV_32FC1,
        )
        return cls(
            image_size=image_size,
            reprojection_matrix=values["Q"],
            left_map=left_map,
            right_map=right_map,
            unit_to_meters=UNIT_TO_METERS[length_unit],
        )


@dataclass(frozen=True)
class StereoFrame:
    left: np.ndarray
    right: np.ndarray
    disparity: np.ndarray
    valid: np.ndarray
    xyz_meters: np.ndarray
    heatmap: np.ndarray


@dataclass(frozen=True)
class Measurement:
    label: str
    start_pixel: tuple[int, int]
    end_pixel: tuple[int, int]
    measured_cm: float
    manual_cm: float | None

    @property
    def absolute_error_cm(self) -> float | None:
        if self.manual_cm is None:
            return None
        return abs(self.measured_cm - self.manual_cm)

    @property
    def relative_error_percent(self) -> float | None:
        if self.manual_cm is None:
            return None
        return self.absolute_error_cm / self.manual_cm * 100.0


class StereoProcessor:
    def __init__(self, calibration: StereoCalibration):
        self.calibration = calibration
        self.disparity_count = 128
        self.minimum_disparity = (
            -self.disparity_count
            if calibration.reprojection_matrix[3, 2] < 0
            else 0
        )
        self.matcher = cv2.StereoSGBM_create(
            minDisparity=self.minimum_disparity,
            numDisparities=self.disparity_count,
            blockSize=5,
            P1=8 * 3 * 5**2,
            P2=32 * 3 * 5**2,
            disp12MaxDiff=1,
            uniquenessRatio=10,
            speckleWindowSize=100,
            speckleRange=32,
            mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY,
        )

    def process(self, left_frame: np.ndarray, right_frame: np.ndarray) -> StereoFrame:
        left = cv2.remap(
            left_frame,
            *self.calibration.left_map,
            interpolation=cv2.INTER_LINEAR,
        )
        right = cv2.remap(
            right_frame,
            *self.calibration.right_map,
            interpolation=cv2.INTER_LINEAR,
        )
        left_gray = cv2.cvtColor(left, cv2.COLOR_BGR2GRAY)
        right_gray = cv2.cvtColor(right, cv2.COLOR_BGR2GRAY)
        disparity = self.matcher.compute(left_gray, right_gray).astype(np.float32) / 16.0

        maximum = self.minimum_disparity + self.disparity_count
        valid = (
            np.isfinite(disparity)
            & (disparity > self.minimum_disparity)
            & (disparity < maximum)
        )
        xyz = cv2.reprojectImageTo3D(disparity, self.calibration.reprojection_matrix)
        xyz *= self.calibration.unit_to_meters

        magnitude = np.zeros_like(disparity)
        magnitude[valid] = np.abs(disparity[valid])
        palette_input = np.zeros(disparity.shape, dtype=np.uint8)
        if np.any(valid):
            ceiling = max(float(np.percentile(magnitude[valid], 98)), 1.0)
            palette_input = np.clip(magnitude / ceiling * 255.0, 0, 255).astype(
                np.uint8
            )
        heatmap = cv2.applyColorMap(palette_input, cv2.COLORMAP_TURBO)
        heatmap[~valid] = (0, 0, 0)
        return StereoFrame(left, right, disparity, valid, xyz, heatmap)


def point_at(frame: StereoFrame, pixel: tuple[int, int], radius: int = 2):
    x, y = pixel
    height, width = frame.valid.shape
    if not (0 <= x < width and 0 <= y < height):
        return None

    x0, x1 = max(0, x - radius), min(width, x + radius + 1)
    y0, y1 = max(0, y - radius), min(height, y + radius + 1)
    usable = frame.valid[y0:y1, x0:x1]
    if not np.any(usable):
        return None
    candidates = frame.xyz_meters[y0:y1, x0:x1][usable]
    candidates = candidates[np.isfinite(candidates).all(axis=1)]
    if not len(candidates):
        return None
    return tuple(float(value) for value in np.median(candidates, axis=0))


def distance_in_centimeters(start_xyz, end_xyz) -> float:
    start = np.asarray(start_xyz, dtype=np.float64)
    end = np.asarray(end_xyz, dtype=np.float64)
    distance = float(np.linalg.norm(end - start) * 100.0)
    if not np.isfinite(distance):
        raise ValueError("Selected endpoints do not produce a finite 3D distance.")
    return distance


def measurement_overlay_lines(
    results: dict[str, Measurement],
    manual_values: dict[str, float | None],
) -> list[str]:
    lines = []
    for label, manual_key in MEASUREMENT_KEYS.values():
        result = results.get(label)
        if result is None:
            text = f"{label}: not measured"
            manual = manual_values[manual_key]
            if manual is not None:
                text += f" | reference {manual:.1f} cm"
        else:
            text = f"{label}: {result.measured_cm:.1f} cm"
            if result.manual_cm is not None:
                text += (
                    f" | ref {result.manual_cm:.1f} cm"
                    f" | error {result.absolute_error_cm:.1f} cm"
                    f" ({result.relative_error_percent:.1f}%)"
                )
        lines.append(text)
    return lines


def point_overlay_text(pixel: tuple[int, int], xyz) -> str:
    if xyz is None:
        return f"Pixel {pixel}: no valid stereo depth"
    return (
        f"Pixel {pixel}: X={xyz[0]:.3f} m, "
        f"Y={xyz[1]:.3f} m, Z={xyz[2]:.3f} m"
    )


def draw_rectification(left: np.ndarray, right: np.ndarray, points: dict):
    pair = np.hstack((left, right))
    height, width = left.shape[:2]
    for row in range(0, height, 40):
        cv2.line(pair, (0, row), (2 * width - 1, row), (0, 255, 0), 1)
    cv2.putText(pair, "LEFT", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    cv2.putText(
        pair, "RIGHT", (width + 10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2
    )

    left_point, right_point = points["left"], points["right"]
    if left_point is not None:
        cv2.drawMarker(
            pair, left_point, (0, 255, 255), cv2.MARKER_CROSS, 18, 2, cv2.LINE_AA
        )
    if right_point is not None:
        shifted = (width + right_point[0], right_point[1])
        cv2.drawMarker(
            pair, shifted, (0, 255, 255), cv2.MARKER_CROSS, 18, 2, cv2.LINE_AA
        )
    if left_point is not None and right_point is not None:
        delta = left_point[1] - right_point[1]
        cv2.putText(
            pair,
            f"Same feature row difference: {delta:+d} px",
            (10, height - 12),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 255, 255),
            2,
        )
    return pair


def save_measurements(filename: Path, measurements: dict[str, Measurement]) -> None:
    if not measurements:
        return
    filename.parent.mkdir(parents=True, exist_ok=True)
    fields = (
        "measurement",
        "measured_cm",
        "manual_cm",
        "absolute_error_cm",
        "relative_error_percent",
        "start_x",
        "start_y",
        "end_x",
        "end_y",
    )
    with filename.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for result in measurements.values():
            writer.writerow(
                {
                    "measurement": result.label,
                    "measured_cm": f"{result.measured_cm:.2f}",
                    "manual_cm": (
                        f"{result.manual_cm:.2f}"
                        if result.manual_cm is not None
                        else ""
                    ),
                    "absolute_error_cm": (
                        f"{result.absolute_error_cm:.2f}"
                        if result.absolute_error_cm is not None
                        else ""
                    ),
                    "relative_error_percent": (
                        f"{result.relative_error_percent:.2f}"
                        if result.relative_error_percent is not None
                        else ""
                    ),
                    "start_x": result.start_pixel[0],
                    "start_y": result.start_pixel[1],
                    "end_x": result.end_pixel[0],
                    "end_y": result.end_pixel[1],
                }
            )
    print(f"Saved measurements: {filename}")


class MeasurementApp:
    def __init__(
        self,
        calibration: StereoCalibration,
        video_left: Path,
        video_right: Path,
        manual_values: dict[str, float | None],
    ):
        self.calibration = calibration
        self.processor = StereoProcessor(calibration)
        self.video_left = video_left
        self.video_right = video_right
        self.manual_values = manual_values
        self.window_rgb = "Stereo measurement"
        self.window_depth = "Disparity heatmap"
        self.window_pair = "Rectified stereo pair"
        self.selected_pixel = None
        self.pending_pixel = None
        self.correspondence = {"left": None, "right": None}
        self.active_measurement = None
        self.first_endpoint = None
        self.results: dict[str, Measurement] = {}

    def _on_image_click(self, event, x, y, _flags, _parameter):
        if event == cv2.EVENT_LBUTTONDOWN:
            self.selected_pixel = (x, y)
            self.pending_pixel = (x, y)
        elif event == cv2.EVENT_RBUTTONDOWN:
            self.selected_pixel = None
            self.pending_pixel = None

    def _on_pair_click(self, event, x, y, _flags, _parameter):
        if event == cv2.EVENT_LBUTTONDOWN:
            width = self.calibration.image_size[0]
            if x < width:
                self.correspondence["left"] = (x, y)
            else:
                self.correspondence["right"] = (x - width, y)
        elif event == cv2.EVENT_RBUTTONDOWN:
            self.correspondence.update(left=None, right=None)

    def _accept_point(self, frame: StereoFrame) -> None:
        if self.pending_pixel is None:
            return
        pixel = self.pending_pixel
        self.pending_pixel = None
        xyz = point_at(frame, pixel)
        if xyz is None:
            print(f"No valid stereo depth at pixel {pixel}; choose another point.")
            return

        if self.active_measurement is None:
            print(
                f"Pixel {pixel}: X={xyz[0]:.3f} m, "
                f"Y={xyz[1]:.3f} m, Z={xyz[2]:.3f} m"
            )
            return

        if self.first_endpoint is None:
            self.first_endpoint = (pixel, xyz)
            print(f"{self.active_measurement[0]}: select the second endpoint.")
            return

        label, manual_key = self.active_measurement
        start_pixel, start_xyz = self.first_endpoint
        measured = distance_in_centimeters(start_xyz, xyz)
        manual = self.manual_values[manual_key]
        item = Measurement(label, start_pixel, pixel, measured, manual)
        self.results[label] = item
        print(f"{label}: {measured:.2f} cm")
        if manual is not None:
            print(
                f"Manual: {manual:.2f} cm | error: "
                f"{item.absolute_error_cm:.2f} cm "
                f"({item.relative_error_percent:.2f}%)"
            )
        self.first_endpoint = None

    def _draw_rgb(self, frame: StereoFrame) -> np.ndarray:
        image = frame.left.copy()
        if self.selected_pixel is not None:
            cv2.drawMarker(
                image,
                self.selected_pixel,
                (0, 255, 0),
                cv2.MARKER_CROSS,
                16,
                2,
                cv2.LINE_AA,
            )
            point_text = point_overlay_text(
                self.selected_pixel, point_at(frame, self.selected_pixel)
            )
        else:
            point_text = None
        if self.first_endpoint is not None:
            cv2.circle(image, self.first_endpoint[0], 6, (0, 255, 255), 2)

        for result in self.results.values():
            cv2.line(image, result.start_pixel, result.end_pixel, (0, 255, 255), 2)
            cv2.circle(image, result.start_pixel, 5, (0, 255, 255), -1)
            cv2.circle(image, result.end_pixel, 5, (0, 255, 255), -1)

        for index, text in enumerate(
            measurement_overlay_lines(self.results, self.manual_values)
        ):
            origin = (12, 22 + index * 20)
            cv2.putText(
                image, text, origin, cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 3
            )
            cv2.putText(
                image,
                text,
                origin,
                cv2.FONT_HERSHEY_SIMPLEX,
                0.42,
                (255, 255, 255),
                1,
            )

        if point_text is not None:
            origin = (12, image.shape[0] - 40)
            cv2.putText(
                image,
                point_text,
                origin,
                cv2.FONT_HERSHEY_SIMPLEX,
                0.42,
                (0, 0, 0),
                3,
            )
            cv2.putText(
                image,
                point_text,
                origin,
                cv2.FONT_HERSHEY_SIMPLEX,
                0.42,
                (0, 255, 255),
                1,
            )

        if self.active_measurement is not None:
            instruction = f"{self.active_measurement[0]}: click two endpoints"
        else:
            instruction = "h person | l length | w width | o object height | Space pause"
        cv2.putText(
            image,
            instruction,
            (12, image.shape[0] - 14),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.38,
            (0, 0, 0),
            3,
        )
        cv2.putText(
            image,
            instruction,
            (12, image.shape[0] - 14),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.38,
            (255, 255, 255),
            1,
        )
        return image

    def _handle_key(self, key: int, paused: bool) -> tuple[bool, bool]:
        if key in (ord("q"), 27):
            return paused, False
        if key == ord(" "):
            paused = not paused
            print("Paused." if paused else "Resumed.")
        elif key == ord("c"):
            self.active_measurement = None
            self.first_endpoint = None
            self.results.clear()
            self.selected_pixel = None
            self.correspondence.update(left=None, right=None)
            print("Cleared measurements and selected points.")
        else:
            key_char = chr(key).lower()
            if key_char in MEASUREMENT_KEYS:
                self.active_measurement = MEASUREMENT_KEYS[key_char]
                self.first_endpoint = None
                print(f"{self.active_measurement[0]}: click two endpoints.")
        return paused, True

    def run(self) -> None:
        left_capture = cv2.VideoCapture(str(self.video_left))
        right_capture = cv2.VideoCapture(str(self.video_right))
        if not left_capture.isOpened() or not right_capture.isOpened():
            left_capture.release()
            right_capture.release()
            raise OSError("Could not open both stereo videos.")

        expected_width, expected_height = self.calibration.image_size
        for name, capture in (("left", left_capture), ("right", right_capture)):
            actual = (
                int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)),
                int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            )
            if actual != (expected_width, expected_height):
                left_capture.release()
                right_capture.release()
                raise ValueError(
                    f"{name} video is {actual[0]}x{actual[1]}, but calibration "
                    f"requires {expected_width}x{expected_height}."
                )

        fps = left_capture.get(cv2.CAP_PROP_FPS)
        wait_ms = max(1, round(1000 / fps)) if fps > 0 else 1
        cv2.namedWindow(self.window_rgb)
        cv2.namedWindow(self.window_depth)
        cv2.namedWindow(self.window_pair)
        cv2.setMouseCallback(self.window_rgb, self._on_image_click)
        cv2.setMouseCallback(self.window_depth, self._on_image_click)
        cv2.setMouseCallback(self.window_pair, self._on_pair_click)
        print(
            "Keys: h=subject height, l=object length, w=object width, "
            "o=object height; click two endpoints."
        )
        print(
            "Pause: Space | Clear: c | Quit: q/Esc. In the rectified pair, "
            "click the same feature in both views to inspect row alignment."
        )

        paused = False
        current = None
        try:
            while True:
                if not paused or current is None:
                    ok_left, image_left = left_capture.read()
                    ok_right, image_right = right_capture.read()
                    if not ok_left or not ok_right:
                        left_capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        right_capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        ok_left, image_left = left_capture.read()
                        ok_right, image_right = right_capture.read()
                    if not ok_left or not ok_right:
                        raise OSError("Could not read a synchronized stereo frame.")
                    current = self.processor.process(image_left, image_right)

                self._accept_point(current)
                cv2.imshow(self.window_rgb, self._draw_rgb(current))
                cv2.imshow(self.window_depth, current.heatmap)
                cv2.imshow(
                    self.window_pair,
                    draw_rectification(current.left, current.right, self.correspondence),
                )
                key = cv2.waitKey(wait_ms) & 0xFF
                paused, keep_running = self._handle_key(key, paused)
                if not keep_running:
                    break
        finally:
            left_capture.release()
            right_capture.release()
            cv2.destroyAllWindows()
            save_measurements(REPORT_FILE, self.results)


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Measure a person and held object from synchronized stereo videos."
    )
    parser.add_argument("--left", type=Path, required=True, help="Left video path")
    parser.add_argument("--right", type=Path, required=True, help="Right video path")
    parser.add_argument(
        "--calibration",
        type=Path,
        default=CALIBRATION_FILE,
        help="Stereo calibration YAML",
    )
    parser.add_argument(
        "--calibration-unit",
        choices=tuple(UNIT_TO_METERS),
        default="cm",
        help="Length unit used to generate the calibration (default: cm for Yuke)",
    )
    parser.add_argument("--person-height-cm", type=float)
    parser.add_argument("--object-length-cm", type=float)
    parser.add_argument("--object-width-cm", type=float)
    parser.add_argument("--object-height-cm", type=float)
    args = parser.parse_args()

    manual_values = {
        "person_height_cm": args.person_height_cm,
        "object_length_cm": args.object_length_cm,
        "object_width_cm": args.object_width_cm,
        "object_height_cm": args.object_height_cm,
    }
    if any(value is not None and value <= 0 for value in manual_values.values()):
        parser.error("Manual comparison values must be positive centimeters.")
    return args, manual_values


def main() -> None:
    args, manual_values = parse_arguments()
    calibration = StereoCalibration.read(args.calibration, args.calibration_unit)
    print(
        f"Calibration values are interpreted as {args.calibration_unit}; "
        "3D coordinates are converted to meters."
    )
    MeasurementApp(
        calibration,
        args.left,
        args.right,
        manual_values,
    ).run()


if __name__ == "__main__":
    main()
