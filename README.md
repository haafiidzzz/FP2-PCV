# Stereo Measurement

A stereo-video measurement program for showing rectification and disparity,
reading 3D points, and estimating a subject's height and a held object's
length, width, and height. Image processing uses OpenCV and NumPy.

## Calibration source

This project uses `calibration/stereo_calibration.yaml`, shared by Yuke
with the instructor's permission. The calibration matrices are used as supplied;
this repository does not claim that its author captured or calibrated that
camera pair. The source is acknowledged so the borrowed calibration is clear.

The Yuke translation has magnitude about `10.357` calibration units, confirmed
to be centimeters. The program's default `--calibration-unit cm` is therefore
appropriate; reprojected 3D coordinates are converted to meters for processing,
and measurements are reported in centimeters. The YAML image size is 640 x 480;
use videos from the matching stereo setup and resolution.

## Supplied recording and evaluation

The synchronized left/right recording used for this submission is included in
`video/left/20261206_001902.mp4` and `video/right/20261206_001902.mp4`. Both
files are 640 x 480 at 30 fps and contain 1514 frames (about 50.5 seconds).

The available manual references are a subject height of 169 cm and an object
length of 24 cm. The object's manual width and height have not been measured,
so no accuracy claim should be made for those dimensions yet. Run the program
with the references to generate `result/measurements.csv`; its measured values
must be filled from the actual interactive run, not estimated from the video:

```bash
.venv/bin/python stereo_measure.py \
  --left video/left/20261206_001902.mp4 \
  --right video/right/20261206_001902.mp4 \
  --person-height-cm 169 \
  --object-length-cm 24
```

In the report, record the resulting measured value and error for subject height
and object length, and add manual width/height references plus their results
once those dimensions have been physically measured. Also capture evidence
from the run showing rectified row alignment and the disparity view.

## Install

Create a virtual environment and install the two external dependencies:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Run a synchronized video pair

Use the included synchronized left/right stereo videos:

```bash
.venv/bin/python stereo_measure.py \
  --left video/left/20261206_001902.mp4 \
  --right video/right/20261206_001902.mp4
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

The video window shows the 3D coordinates of the selected pixel and a live
summary of subject height and object length, width, and height. Press `h`, `l`,
`w`, or `o` and click the two endpoints to calculate each measurement.

Press `c` to clear measurements and selected points, right-click to clear the
selection in the active image window, and `q` or `Esc` to quit. Completed
measurements are written to `result/measurements.csv`.

### Compare with physical measurements

Measure the subject and all three object dimensions manually. Pass those actual
values in centimeters to have the program report absolute and relative error.
For example, the supplied manual reference for the subject is 169 cm:

```bash
.venv/bin/python stereo_measure.py \
  --left video/left/20261206_001902.mp4 \
  --right video/right/20261206_001902.mp4 \
  --person-height-cm 169
```

The optional object arguments are `--object-length-cm`, `--object-width-cm`,
and `--object-height-cm`. The supplied 169 cm subject height is displayed as
the manual reference and used to calculate error. Use actual tape-measured
object dimensions for these optional arguments; do not use estimates as
evaluation ground truth. The CSV stores the program measurement, manual
reference, and errors when a reference was supplied.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```
