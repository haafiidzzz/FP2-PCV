# Stereo Measurement

A stereo-video project with three separate program outputs: stereo
rectification, disparity with selected-point 3D coordinates, and subject/object measurement.
Image processing uses OpenCV and NumPy. Shared calibration and geometry code
lives in `stereo_common.py`.

## Supplied recording and evaluation

The synchronized left/right recording used for this submission is included in
`video/left/20261206_001902.mp4` and `video/right/20261206_001902.mp4`. Both
files are 640 x 480 at 30 fps and contain 1514 frames (about 50.5 seconds).

The manual references are a subject height of 169 cm and object dimensions of
24 cm long, 12 cm wide, and 12 cm high. These are the measurement program's
default reference values. Run the program to generate `result/measurements.csv`;
its measured values must come from the actual interactive run, not be estimated
from the video:

```powershell
.\.venv\Scripts\python.exe measurement.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

In the report, record the resulting measured value and error for subject height
and all three object dimensions. Also capture evidence from the run showing
rectified row alignment and the disparity view.

## Install

From PowerShell in the project folder, create a virtual environment and install
the two external dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Three program outputs

All commands use the synchronized left/right video pair and the same
calibration. Run each output separately.

### 1. Rectification

Shows the rectified left and right frames with horizontal guide lines. Click
the same visual feature once in each half to display its row difference. The
on-screen labels identify each camera view and show the row difference and
controls.

```powershell
.\.venv\Scripts\python.exe rectification.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

### 2. Disparity and 3D coordinates

Shows the stereo heatmap. Click a point on the rectified left image to display
its pixel coordinates and X/Y/Z coordinates in meters, both on screen and in
the terminal.

```powershell
.\.venv\Scripts\python.exe disparity_distance.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

### 3. Measurement

Press `h`, `l`, `w`, or `o`, then click the two endpoints to measure subject
height, object length, width, or height. Results are in centimeters and saved
to `result/measurements.csv` when the program exits. On-screen labels show the
active measurement, click status, selected endpoints, and recent results.

```powershell
.\.venv\Scripts\python.exe measurement.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4"
```

The default manual references are 169 cm for subject height, 24 cm for object
length, and 12 cm each for object width and height. Pass
`--person-height-cm`, `--object-length-cm`, `--object-width-cm`, or
`--object-height-cm` to override a reference.

## Video input requirements

Both files must be synchronized, use the same dimensions, and match the
calibration's 640 x 480 image size. The video frames loop at the end.

### Compare with physical measurements

Measure the subject and all three object dimensions manually. The program uses
the recorded references by default; pass different actual values in
centimeters to override them. For example:

```powershell
.\.venv\Scripts\python.exe measurement.py --left "video\left\20261206_001902.mp4" --right "video\right\20261206_001902.mp4" --person-height-cm 170
```

The other override arguments are `--object-length-cm`, `--object-width-cm`,
and `--object-height-cm`. Use actual tape-measured dimensions as evaluation
ground truth. The CSV stores each program measurement and its manual
comparison.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
