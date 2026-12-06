# Stereo Measurement

A stereo-video measurement program for showing rectification and disparity,
reading 3D points, and estimating a subject's height and a held object's
length, width, and height. Image processing uses OpenCV and NumPy.

## Calibration source

This project uses `calibration/stereo_calibration_yuke.yaml`, shared by Yuke
with the instructor's permission. The calibration matrices are used as supplied;
this repository does not claim that its author captured or calibrated that
camera pair. The source is acknowledged so the borrowed calibration is clear.

The Yuke translation has magnitude about `10.357` calibration units. The program
defaults to interpreting those units as centimeters, then converts reprojected
3D coordinates to meters. Verify the unit against the checkerboard square size
used to create the YAML. Override it with `--calibration-unit m` or
`--calibration-unit mm` if the calibration source confirms a different unit.
The YAML image size is 640 x 480; use videos from the matching stereo setup and
resolution.

## Install

Create a virtual environment and install the two external dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Run a synchronized video pair

The recording is kept outside this repository because it contains a person.
Provide your own left/right stereo videos:

```bash
.venv/bin/python stereo_measure.py \
  --left video/left/recording.mp4 \
  --right video/right/recording.mp4
```

Both files must be synchronized, use the same dimensions, and match the
calibration's 640 x 480 image size. The video frames loop at the end.

### Measuring

Pause at a frame with `Space`, then choose a measurement and click its two
endpoints on the RGB window:

| Key | Measurement | Endpoints |
|---|---|---|
| `h` | Subject height | Top of head and bottom of visible feet |
| `l` | Object length | Ends of the object's longest side |
| `w` | Object width | Ends of the perpendicular side |
| `o` | Object height | Bottom and top of the object |

Measurements are reported in centimeters. In the rectified-pair window, click
the same visual feature in the left and right views. The displayed row
difference should be near zero. The disparity heatmap is normalized for
display and is not itself a metric distance scale.

Press `c` to clear measurements and selected points, right-click to clear the
selection in the active image window, and `q` or `Esc` to quit. Completed
measurements are written to `result/measurements.csv`.

### Compare with physical measurements

Measure the subject and all three object dimensions manually. Pass those actual
values in centimeters to have the program report absolute and relative error.
For example, after measuring the subject:

```bash
.venv/bin/python stereo_measure.py \
  --left video/left/recording.mp4 \
  --right video/right/recording.mp4 \
  --person-height-cm ACTUAL_HEIGHT
```

The optional object arguments are `--object-length-cm`, `--object-width-cm`,
and `--object-height-cm`. Replace placeholders only with tape-measured values;
do not use estimates as evaluation ground truth. The CSV stores the program
measurement, manual reference, and errors when a reference was supplied.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```
