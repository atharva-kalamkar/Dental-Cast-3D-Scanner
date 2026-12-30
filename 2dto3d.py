"""Convert laser pixels to a rotating point cloud.

Metric mode intersects camera rays with a calibrated laser plane. Without
calibration, the legacy angle/depth approximation is explicitly non-metric.
"""
from pathlib import Path
import re
import csv
import numpy as np
import config

def image_angle(filename, index, angle_step_deg=config.ANGLE_STEP_DEG):
    """Use a trailing integer in the filename when present, else sorted index."""
    match = re.search(r"(\d+)(?=\.[^.]+$)", filename)
    step = int(match.group(1)) if match else index
    return np.deg2rad(step * angle_step_deg)

def triangulate_pixel(x, y, camera_matrix=None, laser_plane=None,
                      approximate_angle_deg=None, approximate_depth=None,
                      camera_origin=None, pixel_scale=None,
                      image_center=None, base_radius=1.0):
    if camera_matrix is not None and laser_plane is not None:
        k = np.asarray(camera_matrix, dtype=float)
        ray = np.linalg.inv(k) @ np.array([x, y, 1.0])
        normal = np.asarray(laser_plane[:3], dtype=float)
        offset = float(laser_plane[3])
        origin = np.zeros(3) if camera_origin is None else np.asarray(camera_origin, dtype=float)
        denom = float(normal @ ray)
        if abs(denom) < 1e-12:
            return None
        distance = -(float(normal @ origin) + offset) / denom
        if distance <= 0:
            return None
        return origin + ray * distance
    if approximate_angle_deg is None or approximate_depth is None:
        return None
    if pixel_scale is not None:
        # Simple prototype mapping: pixel offset estimates radial and vertical
        # position. This is intentionally approximate, not a calibrated measure.
        center_x, center_y = image_center or (160.0, 120.0)
        radius = float(base_radius) + (float(x)-center_x)/float(pixel_scale)
        height = (center_y-float(y))/float(pixel_scale)
        return np.array([radius, height, 0.0], dtype=float)
    # Legacy assumption: depth and laser angle map the horizontal pixel to X.
    x_mm = float(x) - float(approximate_depth) * np.tan(np.deg2rad(approximate_angle_deg))
    return np.array([x_mm, float(y), float(approximate_depth)], dtype=float)

def convert_folder(points_folder, output_file, camera_matrix=None, laser_plane=None,
                   approximate=True, angle_step_deg=config.ANGLE_STEP_DEG,
                   angles_file=None, camera_origin=None, rotation_sign=1,
                   pixel_scale=None, image_center=None, base_radius=1.0):
    folder = Path(points_folder)
    files = sorted(folder.glob("*.txt"))
    if not files:
        raise FileNotFoundError(f"No point coordinate files in {folder}")
    all_points = []
    angle_by_name = {}
    if angles_file:
        with Path(angles_file).open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                angle_by_name[row["image"]] = np.deg2rad(float(row["angle_deg"]))
    for index, path in enumerate(files):
        data = np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2)
        image_name = path.stem + ".jpg"
        theta = angle_by_name.get(image_name, image_angle(path.name, index, angle_step_deg))
        theta *= rotation_sign
        for x, y in data[:, :2]:
            p = triangulate_pixel(x, y, camera_matrix, laser_plane,
                config.APPROX_LASER_ANGLE_DEG if approximate else None,
                config.APPROX_DEPTH if approximate else None, camera_origin,
                pixel_scale, image_center, base_radius)
            if p is None or not np.isfinite(p).all():
                continue
            # Rotate scanner-frame points into the object reference frame.
            px, py, pz = p
            all_points.append((px*np.cos(theta)+pz*np.sin(theta), py,
                               -px*np.sin(theta)+pz*np.cos(theta)))
    if not all_points:
        raise ValueError("No valid 3D points; supply calibration or enable approximation")
    output = Path(output_file)
    output.parent.mkdir(parents=True, exist_ok=True)
    result = np.asarray(all_points, dtype=float)
    np.savetxt(output, result, delimiter=",", fmt="%.6f", header="x,y,z", comments="")
    return result

if __name__ == "__main__":
    print("WARNING: using uncalibrated legacy approximation (not metric)")
    convert_folder(config.POINTS_DIR, config.OUTPUT_DIR / "3D_points.txt")
