"""Shared calibration and stereo geometry helpers for the three task stages."""
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

CALIBRATION_FILE = Path("calibration/stereo_calibration.yaml")
UNIT_TO_METERS = {"m": 1.0, "cm": 0.01, "mm": 0.001}


@dataclass(frozen=True)
class StereoCalibration:
    image_size: tuple[int, int]
    reprojection_matrix: np.ndarray
    left_map: tuple[np.ndarray, np.ndarray]
    right_map: tuple[np.ndarray, np.ndarray]
    unit_to_meters: float

    @classmethod
    def read(cls, filename: Path, length_unit: str = "cm"):
        if length_unit not in UNIT_TO_METERS:
            raise ValueError(f"Unsupported calibration unit: {length_unit}")
        if not filename.is_file():
            raise FileNotFoundError(f"Calibration file not found: {filename}")
        storage = cv2.FileStorage(str(filename), cv2.FILE_STORAGE_READ)
        if not storage.isOpened():
            raise OSError(f"Could not open calibration file: {filename}")
        try:
            names = ("mtx_left", "dist_left", "mtx_right", "dist_right", "R1", "R2", "P1", "P2", "Q", "image_size")
            values = {name: storage.getNode(name).mat() for name in names}
        finally:
            storage.release()
        missing = [name for name, value in values.items() if value is None]
        if missing:
            raise ValueError(f"Calibration file is missing required matrices: {', '.join(missing)}")
        size = tuple(int(round(v)) for v in values["image_size"].ravel()[:2])
        left_map = cv2.initUndistortRectifyMap(values["mtx_left"], values["dist_left"], values["R1"], values["P1"], size, cv2.CV_32FC1)
        right_map = cv2.initUndistortRectifyMap(values["mtx_right"], values["dist_right"], values["R2"], values["P2"], size, cv2.CV_32FC1)
        return cls(size, values["Q"], left_map, right_map, UNIT_TO_METERS[length_unit])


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
    def absolute_error_cm(self):
        return None if self.manual_cm is None else abs(self.measured_cm - self.manual_cm)

    @property
    def relative_error_percent(self):
        return None if self.manual_cm is None else self.absolute_error_cm / self.manual_cm * 100.0


class StereoProcessor:
    def __init__(self, calibration: StereoCalibration):
        self.calibration = calibration
        self.disparity_count = 128
        self.minimum_disparity = -128 if calibration.reprojection_matrix[3, 2] < 0 else 0
        self.matcher = cv2.StereoSGBM_create(minDisparity=self.minimum_disparity, numDisparities=128, blockSize=5, P1=8 * 3 * 5**2, P2=32 * 3 * 5**2, disp12MaxDiff=1, uniquenessRatio=10, speckleWindowSize=100, speckleRange=32, mode=cv2.STEREO_SGBM_MODE_SGBM_3WAY)

    def rectify(self, left_frame, right_frame):
        left = cv2.remap(left_frame, *self.calibration.left_map, interpolation=cv2.INTER_LINEAR)
        right = cv2.remap(right_frame, *self.calibration.right_map, interpolation=cv2.INTER_LINEAR)
        return left, right

    def process(self, left_frame, right_frame):
        left, right = self.rectify(left_frame, right_frame)
        gray_left = cv2.cvtColor(left, cv2.COLOR_BGR2GRAY)
        gray_right = cv2.cvtColor(right, cv2.COLOR_BGR2GRAY)
        disparity = self.matcher.compute(gray_left, gray_right).astype(np.float32) / 16.0
        maximum = self.minimum_disparity + self.disparity_count
        valid = np.isfinite(disparity) & (disparity > self.minimum_disparity) & (disparity < maximum)
        xyz = cv2.reprojectImageTo3D(disparity, self.calibration.reprojection_matrix)
        xyz *= self.calibration.unit_to_meters
        magnitude = np.zeros_like(disparity)
        magnitude[valid] = np.abs(disparity[valid])
        palette = np.zeros(disparity.shape, dtype=np.uint8)
        if np.any(valid):
            ceiling = max(float(np.percentile(magnitude[valid], 98)), 1.0)
            palette = np.clip(magnitude / ceiling * 255.0, 0, 255).astype(np.uint8)
        heatmap = cv2.applyColorMap(palette, cv2.COLORMAP_TURBO)
        heatmap[~valid] = (0, 0, 0)
        return StereoFrame(left, right, disparity, valid, xyz, heatmap)


def point_at(frame: StereoFrame, pixel: tuple[int, int], radius: int = 2):
    x, y = pixel
    h, w = frame.valid.shape
    if not (0 <= x < w and 0 <= y < h):
        return None
    x0, x1 = max(0, x-radius), min(w, x+radius+1)
    y0, y1 = max(0, y-radius), min(h, y+radius+1)
    valid = frame.valid[y0:y1, x0:x1]
    if not np.any(valid):
        return None
    candidates = frame.xyz_meters[y0:y1, x0:x1][valid]
    candidates = candidates[np.isfinite(candidates).all(axis=1)]
    return tuple(float(v) for v in np.median(candidates, axis=0)) if len(candidates) else None


def distance_in_centimeters(start_xyz, end_xyz):
    distance = float(np.linalg.norm(np.asarray(end_xyz, dtype=np.float64) - np.asarray(start_xyz, dtype=np.float64)) * 100.0)
    if not np.isfinite(distance):
        raise ValueError("Selected endpoints do not produce a finite 3D distance.")
    return distance


def draw_info_panel(image, lines, x=10, y=10, font_scale=0.55, line_height=25):
    """Draw readable white status text over a dark, padded background."""
    if not lines:
        return image
    font = cv2.FONT_HERSHEY_SIMPLEX
    thickness = 1
    widths = [cv2.getTextSize(str(line), font, font_scale, thickness)[0][0] for line in lines]
    panel_width = min(max(widths, default=0) + 24, image.shape[1] - x - 8)
    panel_height = len(lines) * line_height + 14
    y = max(4, min(y, image.shape[0] - panel_height - 4))
    cv2.rectangle(image, (x, y), (x + panel_width, y + panel_height), (20, 20, 20), -1)
    cv2.rectangle(image, (x, y), (x + panel_width, y + panel_height), (100, 100, 100), 1)
    for index, line in enumerate(lines):
        baseline = y + 22 + index * line_height
        cv2.putText(image, str(line), (x + 12, baseline), font, font_scale, (255, 255, 255), thickness, cv2.LINE_AA)
    return image


def draw_rectification(left, right, points):
    pair = np.hstack((left, right))
    h, w = left.shape[:2]
    for row in range(0, h, 40):
        cv2.line(pair, (0, row), (2*w-1, row), (0, 255, 0), 1)
    draw_info_panel(pair, ["RECTIFICATION | klik fitur yang sama di kiri dan kanan | q: keluar"], y=8, font_scale=.55)
    draw_info_panel(pair, ["KAMERA KIRI"], x=10, y=48, font_scale=.5, line_height=22)
    draw_info_panel(pair, ["KAMERA KANAN"], x=w+10, y=48, font_scale=.5, line_height=22)
    lp, rp = points["left"], points["right"]
    if lp is not None:
        cv2.drawMarker(pair, lp, (0, 255, 255), cv2.MARKER_CROSS, 18, 2, cv2.LINE_AA)
    if rp is not None:
        cv2.drawMarker(pair, (w+rp[0], rp[1]), (0, 255, 255), cv2.MARKER_CROSS, 18, 2, cv2.LINE_AA)
    if lp is not None and rp is not None:
        draw_info_panel(pair, [f"SELISIH BARIS TITIK: {lp[1]-rp[1]:+d} piksel"], y=h-48, font_scale=.58)
    else:
        draw_info_panel(pair, ["Klik satu titik di kiri, lalu titik yang sama di kanan | Klik kanan untuk reset"], y=h-48, font_scale=.45, line_height=22)
    return pair
