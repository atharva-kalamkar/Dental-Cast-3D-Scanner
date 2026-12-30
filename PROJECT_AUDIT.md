# Project audit

## Files inspected

The workspace was initially empty. The eight scripts supplied from the user's Desktop source folder were copied unchanged to `.original_backup/` before edits.

| File | Original purpose and behavior | Audit findings / current status |
|---|---|---|
| `2dto3d.py` | Read text coordinate files, assumed 360 views at 1 degree, subtracted an assumed 44 degree laser offset and rotated points. | Assumed units/depth and input order were undocumented; it expected `(y,x)` while `points.py` saved `(y,x)` accidentally. Reworked with explicit `(x,y)`, filename-derived angles, calibrated ray-plane intersection, and clearly labeled approximation. |
| `crop.py` | Interactive ROI from fixed `360/image_084.jpg`, apply to JPG/PNG. | Hard-coded reference, no saved ROI, weak validation. Reworked to reusable, validated crop functions and saved ROI support. |
| `crop1.py` | Apply fixed pixel ROI to JPGs. | Duplicate crop behavior and hard-coded coordinates. Kept as a small compatibility wrapper. |
| `extract.py` | Grayscale brightness threshold, contour vertices, save marked image. | Does not distinguish red from bright background; unreadable input could crash. Reworked to dual-range HSV red masking and noise cleanup. |
| `mesh.py` | Open3D Poisson reconstruction and OBJ export. | No empty/insufficient-data checks, no density trimming, import has side effects. Reworked as a callable optional Open3D stage. |
| `plot.py` | Load and scatter XYZ from `3D_points.txt`. | No validation or labeled unit semantics; import has side effects. Reworked as callable visualization. |
| `points.py` | Threshold marked images and save nonzero pixel locations. | `np.where` gives `(y,x)`, contrary to comment claiming `(x,y)`; `.jpeg` extension mapping was incomplete. Reworked to emit `(x,y)` per matching image stem. |
| `sy.py` | Interactive crop selection on hard-coded `120/image_000.jpg`. | Hard-coded path and no invalid-image handling. Kept as wrapper over shared cropping function. |

## Missing inputs and scripts

Not supplied: `360.py`, `capture.py`, `complete.py`, `transform.py`; the original folders `360/`, `120/`, `captured_images/`, `360_crop/`, `laser_detected/`, `laser_points/`, `60/`, `test/`; and `3D_points.txt` / `3D_object.obj`. No actual scan images or data were found, so no real-cast result can be reported.

## Existing overlap and pipeline gaps

`crop.py`, `crop1.py`, and `sy.py` overlap in ROI cropping. `extract.py` and `points.py` overlap in laser pixel discovery; the updated pipeline centralizes detection through the same HSV mask. The original scripts had no integrated pipeline, calibration workflow, robust coordinate convention, point filtering, portable output handling, or tests.

## Implementation and known limits

The real-image pipeline remains offline and requires frames in `captured_images/`. The simulation now uses two simple sample objects and a pixel-scale approximation, not a physical camera/laser calibration. Pixel offsets estimate radial and vertical position, then the recorded turntable angle rotates each profile. These coordinates are arbitrary simulation units.

The eraser and aligner demos write separate files under `output/eraser/` and `output/aligner/`. Poisson meshing requires Open3D. No hardware pins, driver type, camera settings, motor sequencing, or capture implementation were present, so hardware operation is not fabricated. The supplied historical experimental data was unavailable.

## Verification

The dependencies are installed in `.venv` (Python 3.13.17, Open3D 0.20.0, pytest 9.2.0). `pytest.ini` directs test temp files to `_pytest_tmp/run_safe` and disables the cache provider. The supplied locked `_pytest_tmp/run` path was left unchanged. `compileall` succeeded and all 10 tests passed with the project-local temp path. The eraser demo completed with the default 3-degree step: 120 images, 38,206 detected pixels, 38,206 reconstructed points, 38,206 PLY vertices, and an OBJ with 51,422 vertices and 102,224 faces. The aligner demo completed with 120 images, 28,988 detected pixels, 28,988 reconstructed points, 28,988 PLY vertices, and an OBJ with 37,560 vertices and 74,971 faces. No physical scan or hardware operation was available to test.

## Simplified simulation

`simulation/dental_model.py` creates a rectangular eraser surface or a simple U-shaped aligner tray. `simulation/laser_simulator.py` quickly projects those samples, adds a narrow red stripe and low image noise, and records the rotation angles. Both output paths run through crop, HSV detection, coordinate extraction, approximate conversion, point-cloud export, and OBJ meshing. The outputs are new synthetic demonstrations, not historical Raspberry Pi results, patient anatomy, or physical accuracy validation.

Six static review images plus a combined pipeline overview for each object are in `results/eraser/` and `results/aligner/`. The full 120-frame datasets are ignored by Git; each object's OBJ and point-cloud PLY and the review images are retained as small representative samples.
