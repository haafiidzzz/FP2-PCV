import csv
import tempfile
import unittest
from pathlib import Path

import numpy as np

from measurement import (
    measurement_overlay_lines,
    point_overlay_text,
    save_measurements,
)
from stereo_common import (
    Measurement,
    StereoCalibration,
    StereoFrame,
    distance_in_centimeters,
    point_at,
)


class StereoMeasurementTests(unittest.TestCase):
    def test_distance_uses_all_three_dimensions_and_returns_centimeters(self):
        distance = distance_in_centimeters((0, 0, 0), (0.03, 0.04, 0))

        self.assertAlmostEqual(distance, 5.0)

    def test_calibration_uses_centimeter_to_meter_scale(self):
        calibration = StereoCalibration.read(
            Path("calibration/stereo_calibration.yaml"), "cm"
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

    def test_point_overlay_formats_metric_coordinates(self):
        text = point_overlay_text((352, 231), (0.466, -0.173, 1.453))

        self.assertEqual(
            text,
            "Pixel (352, 231): X=0.466 m, Y=-0.173 m, Z=1.453 m",
        )

    def test_measurement_overlay_shows_height_reference_and_object_status(self):
        result = Measurement(
            "Subject height",
            (10, 20),
            (15, 200),
            measured_cm=170.0,
            manual_cm=169.0,
        )
        lines = measurement_overlay_lines(
            {"Subject height": result},
            {
                "person_height_cm": 169.0,
                "object_length_cm": None,
                "object_width_cm": None,
                "object_height_cm": None,
            },
        )

        self.assertIn(
            "Subject height: 170.0 cm | ref 169.0 cm | error 1.0 cm (0.6%)",
            lines,
        )
        self.assertIn("Object length: not measured", lines)
        self.assertIn("Object width: not measured", lines)
        self.assertIn("Object height: not measured", lines)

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
