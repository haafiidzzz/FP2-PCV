import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np

from stereo_measure import (
    Measurement,
    StereoCalibration,
    StereoFrame,
    distance_in_centimeters,
    point_at,
    save_measurements,
)


class StereoMeasurementTests(unittest.TestCase):
    def test_distance_uses_all_three_dimensions_and_returns_centimeters(self):
        distance = distance_in_centimeters((0, 0, 0), (0.03, 0.04, 0))

        self.assertAlmostEqual(distance, 5.0)

    def test_yuke_calibration_uses_centimeter_to_meter_scale(self):
        calibration = StereoCalibration.read(
            Path("calibration/stereo_calibration_yuke.yaml"), "cm"
        )

        self.assertEqual(calibration.image_size, (640, 480))
        self.assertEqual(calibration.unit_to_meters, 0.01)

    def test_point_lookup_uses_valid_neighbor_median(self):
        valid = np.array([[True, True], [False, True]])
        xyz = np.array(
            [
                [[1.0, 2.0, 3.0], [3.0, 4.0, 5.0]],
                [[0.0, 0.0, 0.0], [5.0, 6.0, 7.0]],
            ],
            dtype=np.float32,
        )
        frame = StereoFrame(
            np.zeros((2, 2, 3), dtype=np.uint8),
            np.zeros((2, 2, 3), dtype=np.uint8),
            np.zeros((2, 2), dtype=np.float32),
            valid,
            xyz,
            np.zeros((2, 2, 3), dtype=np.uint8),
        )

        point = point_at(frame, (0, 0), radius=1)

        self.assertEqual(point, (3.0, 4.0, 5.0))

    def test_report_saves_manual_comparison(self):
        result = Measurement(
            "Subject height",
            (10, 20),
            (15, 200),
            measured_cm=170.0,
            manual_cm=168.0,
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "measurements.csv"
            save_measurements(path, {"Subject height": result})

            with path.open(newline="", encoding="utf-8") as source:
                row = next(csv.DictReader(source))

        self.assertEqual(row["measured_cm"], "170.00")
        self.assertEqual(row["manual_cm"], "168.00")
        self.assertEqual(row["absolute_error_cm"], "2.00")
        self.assertEqual(row["start_x"], "10")


if __name__ == "__main__":
    unittest.main()
