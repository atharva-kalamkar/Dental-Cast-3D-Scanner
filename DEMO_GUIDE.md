# Eraser and aligner demo guide

These are synthetic software examples only. They do not use or verify the Raspberry Pi scanner and do not represent historical scan files.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run each object

```powershell
python main.py demo --object eraser
python main.py demo --object aligner
```

Both commands generate 120 views using the default 3 degree turntable step. The pipeline creates the object surface, renders images with a red laser line, applies cropping, detects red pixels, saves `(x,y)` coordinates, maps them to approximate coordinates, combines the rotated profiles, saves a point cloud, and creates an OBJ mesh.

To change the angle interval, pass `--step`, for example:

```powershell
python main.py demo --object eraser --step 10
```

To open the input image, detection, point cloud, and mesh views:

```powershell
python main.py demo --object aligner --show
```

Static review images generated from the verified outputs are available here:

![Eraser simulation stages](results/eraser/pipeline_overview.png)

![Aligner simulation stages](results/aligner/pipeline_overview.png)

The individual original frame, laser detection, extracted pixels, point cloud, and mesh images are saved alongside each overview in the corresponding `results/` folder.

## Find the outputs

The eraser run writes under `output/eraser/`; the aligner run writes under `output/aligner/`. Each folder contains the generated `captured_images/`, `cropped_images/`, marked `laser_detected/`, extracted `laser_points/`, `rotation_angles.csv`, and `SIMULATION.txt`, plus `3D_points.txt`, `3D_points.csv`, `point_cloud.ply`, and `3D_object.obj`.

The coordinate map is deliberately simple: pixel horizontal offset estimates radius, pixel vertical offset estimates height, and the recorded angle rotates each profile around the vertical axis. All values are arbitrary simulation units. No millimetre accuracy is claimed.

## Tests

```powershell
python -m compileall .
python -m pytest -v
```

The tests cover both object models, synthetic laser image creation, red detection, pixel extraction, angle metadata, approximate conversion, point-cloud writing, and OBJ export.
