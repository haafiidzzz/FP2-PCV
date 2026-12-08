"""Output 3: measure subject and object dimensions from stereo video."""
import argparse
import csv
from pathlib import Path

import cv2

from stereo_common import (
    CALIBRATION_FILE, Measurement, StereoCalibration, StereoProcessor,
    draw_info_panel, point_at, distance_in_centimeters,
)

KEYS = {"h": "Subject height", "l": "Object length", "w": "Object width", "o": "Object height"}
MEASUREMENT_KEYS = {
    "h": ("Subject height", "person_height_cm"),
    "l": ("Object length", "object_length_cm"),
    "w": ("Object width", "object_width_cm"),
    "o": ("Object height", "object_height_cm"),
}


def measurement_overlay_lines(results, manual_values):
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
                text += f" | ref {result.manual_cm:.1f} cm | error {result.absolute_error_cm:.1f} cm ({result.relative_error_percent:.1f}%)"
        lines.append(text)
    return lines


def point_overlay_text(pixel, xyz):
    if xyz is None:
        return f"Pixel {pixel}: no valid stereo depth"
    return f"Pixel {pixel}: X={xyz[0]:.3f} m, Y={xyz[1]:.3f} m, Z={xyz[2]:.3f} m"


def save_measurements(filename: Path, measurements):
    if not measurements:
        return
    filename.parent.mkdir(parents=True, exist_ok=True)
    fields = ("measurement", "measured_cm", "manual_cm", "absolute_error_cm", "relative_error_percent", "start_x", "start_y", "end_x", "end_y")
    with filename.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        for result in measurements.values():
            writer.writerow({
                "measurement": result.label,
                "measured_cm": f"{result.measured_cm:.2f}",
                "manual_cm": "" if result.manual_cm is None else f"{result.manual_cm:.2f}",
                "absolute_error_cm": "" if result.absolute_error_cm is None else f"{result.absolute_error_cm:.2f}",
                "relative_error_percent": "" if result.relative_error_percent is None else f"{result.relative_error_percent:.2f}",
                "start_x": result.start_pixel[0], "start_y": result.start_pixel[1],
                "end_x": result.end_pixel[0], "end_y": result.end_pixel[1],
            })
    print(f"Saved measurements: {filename}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--left", type=Path, required=True); parser.add_argument("--right", type=Path, required=True)
    parser.add_argument("--calibration", type=Path, default=CALIBRATION_FILE)
    parser.add_argument("--output", type=Path, default=Path("result/measurements.csv"))
    parser.add_argument("--person-height-cm", type=float, default=169.0)
    parser.add_argument("--object-length-cm", type=float, default=24.0)
    parser.add_argument("--object-width-cm", type=float, default=12.0)
    parser.add_argument("--object-height-cm", type=float, default=12.0)
    args = parser.parse_args()
    manual = {"Subject height": args.person_height_cm, "Object length": args.object_length_cm, "Object width": args.object_width_cm, "Object height": args.object_height_cm}
    processor = StereoProcessor(StereoCalibration.read(args.calibration))
    left = cv2.VideoCapture(str(args.left)); right = cv2.VideoCapture(str(args.right))
    active = None; first = None; pending = None; paused = False; current = None; results = []
    def click(event, x, y, flags, _):
        nonlocal pending
        if event == cv2.EVENT_LBUTTONDOWN: pending = (x, y)
    cv2.namedWindow("Measurement - select two endpoints"); cv2.setMouseCallback("Measurement - select two endpoints", click)
    try:
        while left.isOpened() and right.isOpened():
            if not paused or current is None:
                ok_l, frame_l = left.read(); ok_r, frame_r = right.read()
                if not ok_l or not ok_r:
                    left.set(cv2.CAP_PROP_POS_FRAMES, 0); right.set(cv2.CAP_PROP_POS_FRAMES, 0); continue
                current = processor.process(frame_l, frame_r)
            if pending is not None:
                pixel = pending; pending = None; xyz = point_at(current, pixel)
                if active is None:
                    print("Pilih jenis pengukuran dulu: h=tinggi subjek, l=panjang objek, w=lebar objek, o=tinggi objek.")
                elif xyz is None: print("Depth tidak valid di titik itu; pilih titik lain.")
                elif first is None: first = (pixel, xyz); print(f"{active}: pilih titik kedua")
                else:
                    value = distance_in_centimeters(first[1], xyz); reference = manual[active]
                    print(f"{active}: {value:.2f} cm" + (f" | manual: {reference:.2f} cm | error: {abs(value-reference):.2f} cm" if reference else ""))
                    results.append((active, value, reference, first[0], pixel)); first = None
            view = current.left.copy()
            # Keep the first endpoint visible while waiting for the second click.
            if first is not None:
                cv2.drawMarker(view, first[0], (0, 255, 255), cv2.MARKER_CROSS, 19, 2)
                cv2.putText(view, "1", (first[0][0] + 10, first[0][1] - 10), cv2.FONT_HERSHEY_SIMPLEX, .7, (0, 255, 255), 2)
            if pending is not None:
                cv2.drawMarker(view, pending, (255, 0, 255), cv2.MARKER_CROSS, 19, 2)
            for name, value, ref, start, end in results:
                cv2.line(view, start, end, (0, 255, 255), 2)
                cv2.circle(view, start, 6, (0, 255, 255), -1)
                cv2.circle(view, end, 6, (255, 0, 255), -1)
            mode = f"PENGUKURAN AKTIF: {active}" if active else "Pilih: h tinggi subjek | l panjang | w lebar | o tinggi objek"
            point_status = "Titik 1 sudah dipilih (kuning); klik titik 2" if first is not None else "Klik dua ujung dimensi yang dipilih"
            recent = [f"{name}: {value:.1f} cm" + (f" | manual {ref:.1f} cm | error {abs(value-ref):.1f} cm" if ref is not None else "") for name, value, ref, _, _ in results[-2:]]
            draw_info_panel(view, [mode, point_status, *recent], font_scale=.43, line_height=21)
            draw_info_panel(view, ["Space: jeda/lanjut | q: simpan hasil dan keluar"], y=view.shape[0]-42, font_scale=.43, line_height=21)
            cv2.imshow("Measurement - select two endpoints", view)
            key = cv2.waitKey(1) & 0xff
            if key in (ord("q"), 27): break
            if key == ord(" "): paused = not paused
            elif chr(key).lower() in KEYS:
                active = KEYS[chr(key).lower()]; first = None; print(f"{active}: klik dua ujung")
    finally:
        left.release(); right.release(); cv2.destroyAllWindows()
        if results:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("w", newline="", encoding="utf-8") as output:
                writer = csv.writer(output); writer.writerow(("measurement", "measured_cm", "manual_cm", "absolute_error_cm", "start_x", "start_y", "end_x", "end_y"))
                for name, value, ref, start, end in results:
                    writer.writerow((name, f"{value:.2f}", "" if ref is None else f"{ref:.2f}", "" if ref is None else f"{abs(value-ref):.2f}", *start, *end))
            print(f"Saved measurements: {args.output}")


if __name__ == "__main__":
    main()
