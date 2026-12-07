# Stereo Measurement

A stereo-video project with three separate program outputs: stereo
rectification, disparity with selected-point 3D coordinates, and subject/object measurement.
Image processing uses OpenCV and NumPy. Shared calibration and geometry code
lives in `stereo_common.py`.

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
.venv/bin/python measurement.py \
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

## Three program outputs

All commands use the synchronized left/right video pair and the same
calibration. Run each output separately.

### 1. Rectification

Shows the rectified left and right frames with horizontal guide lines. Click
the same visual feature once in each half to display its row difference. The
on-screen labels identify each camera view and show the row difference and
controls.

```bash
.venv/bin/python rectification.py \
  --left video/left/20261206_001902.mp4 \
  --right video/right/20261206_001902.mp4
```

### 2. Disparity and 3D coordinates

Shows the stereo heatmap. Click a point on the rectified left image to display
its pixel coordinates and X/Y/Z coordinates in meters, both on screen and in
the terminal.

```bash
.venv/bin/python disparity_distance.py \
  --left video/left/20261206_001902.mp4 \
  --right video/right/20261206_001902.mp4
```

### 3. Measurement

Press `h`, `l`, `w`, or `o`, then click the two endpoints to measure subject
height, object length, width, or height. Results are in centimeters and saved
to `result/measurements.csv` when the program exits. On-screen labels show the
active measurement, click status, selected endpoints, and recent results.

```bash
.venv/bin/python measurement.py \
  --left video/left/20261206_001902.mp4 \
  --right video/right/20261206_001902.mp4 \
  --person-height-cm 169 \
  --object-length-cm 24
```

The manual reference arguments are optional. Add
`--object-width-cm` and `--object-height-cm` only after measuring those
dimensions physically.

## Video input requirements

Both files must be synchronized, use the same dimensions, and match the
calibration's 640 x 480 image size. The video frames loop at the end.

### Compare with physical measurements

Measure the subject and all three object dimensions manually. Pass those actual
values in centimeters to the measurement program to report the comparison.
For example, the supplied manual reference for the subject is 169 cm:

```bash
.venv/bin/python measurement.py \
  --left video/left/20261206_001902.mp4 \
  --right video/right/20261206_001902.mp4 \
  --person-height-cm 169
```

The optional object arguments are `--object-length-cm`, `--object-width-cm`,
and `--object-height-cm`. Use actual tape-measured dimensions as evaluation
ground truth. The CSV stores each program measurement and the manual comparison
when a reference was supplied.

## Tests

```bash
.venv/bin/python -m unittest discover -s tests -v
```
