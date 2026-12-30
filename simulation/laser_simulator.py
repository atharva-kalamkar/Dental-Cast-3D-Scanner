"""Quick, approximate renderer for rotating demo objects and a red laser stripe."""
import csv
from pathlib import Path
import cv2
import numpy as np

def _rotate_y(points, angle):
    """Rotate the simulated object around its vertical Y axis."""
    c, s = np.cos(angle), np.sin(angle)
    x, y, z = points.T
    return np.column_stack((x*c-z*s, y, x*s+z*c))

def _project(points, width, height):
    """Use a small pinhole projection for a quick camera-like image."""
    camera_x, camera_y, camera_z = 0.62, 0.0, -4.5
    focal = 210.0
    z = points[:, 2]-camera_z
    good = z > 0.1
    u = focal*(points[:, 0]-camera_x)/z+width/2
    v = -focal*(points[:, 1]-camera_y)/z+height/2
    return np.column_stack((u, v)), good

def generate_scan_images(model_points, output_folder, angle_step_deg=3,
                         width=240, height=180, noise_std=1.0, seed=42):
    """Save sequential synthetic views and CSV rotation metadata.

    This draws projected samples and a red stripe directly; it is a fast
    demonstration renderer, not a physical light-transport simulation.
    """
    if not 1 <= int(angle_step_deg) <= 45:
        raise ValueError("angle_step_deg must be between 1 and 45")
    output = Path(output_folder)
    output.mkdir(parents=True, exist_ok=True)
    points = np.asarray(model_points, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or len(points) == 0:
        raise ValueError("model_points must be a non-empty Nx3 array")
    rng = np.random.default_rng(seed)
    images = []
    rows = []
    for index, angle_deg in enumerate(range(0, 360, int(angle_step_deg))):
        rotated = _rotate_y(points, np.deg2rad(angle_deg))
        uv, in_front = _project(rotated, width, height)
        image = np.zeros((height, width, 3), dtype=np.uint8)
        pixels = np.rint(uv[in_front]).astype(int)
        visible = ((pixels[:, 0] >= 0) & (pixels[:, 0] < width) &
                   (pixels[:, 1] >= 0) & (pixels[:, 1] < height))
        image[pixels[visible, 1], pixels[visible, 0]] = (72, 76, 82)
        if noise_std:
            noise = rng.normal(0, noise_std, image.shape)
            image = np.clip(image.astype(float)+noise, 0, 255).astype(np.uint8)
        # The fixed scanner laser is represented by a thin x=0 slice.
        stripe = rotated[np.abs(rotated[:, 0]) < 0.035]
        stripe_uv, stripe_front = _project(stripe, width, height)
        stripe_pixels = np.rint(stripe_uv[stripe_front]).astype(int)
        visible = ((stripe_pixels[:, 0] >= 1) & (stripe_pixels[:, 0] < width-1) &
                   (stripe_pixels[:, 1] >= 1) & (stripe_pixels[:, 1] < height-1))
        for x, y in stripe_pixels[visible]:
            cv2.circle(image, (int(x), int(y)), 1, (0, 0, 255), -1)
        name = f"image_{index:03d}.jpg"
        path = output / name
        if not cv2.imwrite(str(path), image, [cv2.IMWRITE_JPEG_QUALITY, 96]):
            raise OSError(f"Could not save {path}")
        images.append(path)
        rows.append((name, angle_deg))
    with (output.parent / "rotation_angles.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("image", "angle_deg"))
        writer.writerows(rows)
    with (output.parent / "SIMULATION.txt").open("w", encoding="utf-8") as f:
        f.write("Synthetic demonstration only. Coordinates are approximate simulation units.\n")
        f.write(f"Rotation step: {int(angle_step_deg)} degrees\n")
        f.write(f"Image size: {width} x {height}\n")
    return images
