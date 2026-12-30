"""Offline dental-cast processing pipeline; hardware capture is intentionally separate."""
import argparse
import importlib.util
from pathlib import Path
import numpy as np
import config
from crop import crop_images
from points import process_folder
from plot import show_points
from mesh import build_mesh

def filter_points(points, z_limit=3.0):
    """Remove non-finite points and gross outliers using a median/MAD bound."""
    points = np.asarray(points, dtype=float)
    points = points[np.isfinite(points).all(axis=1)]
    if len(points) < 4:
        return points
    center = np.median(points, axis=0)
    distance = np.linalg.norm(points-center, axis=1)
    median = np.median(distance)
    mad = np.median(np.abs(distance-median))
    limit = median + z_limit * max(1.4826*mad, 1e-12)
    return points[distance <= limit]

def save_cloud(points, output_dir, ply_name="3D_points.ply"):
    out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
    points = filter_points(points)
    if not len(points):
        raise ValueError("No valid points to save")
    text_name = "3D_points.txt"
    csv_name = "3D_points.csv"
    np.savetxt(out / text_name, points, delimiter=",", fmt="%.6f", header="x,y,z", comments="")
    np.savetxt(out / csv_name, points, delimiter=",", fmt="%.6f", header="x,y,z", comments="")
    # ASCII PLY keeps point-cloud export available without Open3D.
    with (out / ply_name).open("w", encoding="ascii") as f:
        f.write(f"ply\nformat ascii 1.0\nelement vertex {len(points)}\nproperty float x\nproperty float y\nproperty float z\nend_header\n")
        np.savetxt(f, points, fmt="%.6f")
    return points

def run_pipeline(roi=None, calibrated=False, show=False, make_mesh=False):
    source = config.CAPTURED_DIR
    crop_images(source, config.CROP_DIR, roi=roi, roi_file=config.ROI_FILE,
                interactive=roi is None and not config.ROI_FILE.exists())
    process_folder(config.CROP_DIR, config.POINTS_DIR, config.DETECTED_DIR)
    # Load conversion module by path because its historical filename begins with a digit.
    module = _triangulation_module()
    if calibrated and (config.CAMERA_MATRIX is None or config.LASER_PLANE is None):
        raise ValueError("Calibrated mode needs camera matrix and laser plane in config.py")
    xyz = module.convert_folder(config.POINTS_DIR, config.OUTPUT_DIR / "3D_points.txt",
        config.CAMERA_MATRIX if calibrated else None,
        config.LASER_PLANE if calibrated else None, approximate=not calibrated)
    save_cloud(xyz, config.OUTPUT_DIR)
    print("3D points are approximate and not metric." if not calibrated else "3D points use supplied calibration.")
    if show:
        show_points(config.OUTPUT_DIR / "3D_points.txt")
    if make_mesh:
        build_mesh(config.OUTPUT_DIR / "3D_points.txt", config.OUTPUT_DIR / "3D_object.obj", config.OUTPUT_DIR / "3D_object.ply")
    return xyz

def _triangulation_module():
    spec = importlib.util.spec_from_file_location("triangulation", config.ROOT / "2dto3d.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def _show_demo(first_image, first_detected, point_file, mesh=None):
    import cv2
    import matplotlib.pyplot as plt
    original = cv2.cvtColor(cv2.imread(str(first_image)), cv2.COLOR_BGR2RGB)
    marked = cv2.cvtColor(cv2.imread(str(first_detected)), cv2.COLOR_BGR2RGB)
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    axes[0].imshow(original); axes[0].set_title("Synthetic laser image"); axes[0].axis("off")
    axes[1].imshow(marked); axes[1].set_title("HSV detected stripe"); axes[1].axis("off")
    plt.tight_layout(); plt.show()
    # Use the project's existing 3D point-cloud viewer for reconstruction.
    show_points(point_file)
    if mesh is not None:
        import open3d as o3d
        o3d.visualization.draw_geometries([mesh], window_name="Synthetic dental-cast mesh")

def run_demo(object_name="eraser", show=False, angle_step_deg=3):
    """Run the simple synthetic eraser or dental-aligner prototype demo."""
    from simulation.dental_model import make_eraser, make_aligner
    from simulation.laser_simulator import generate_scan_images

    if object_name not in ("eraser", "aligner"):
        raise ValueError("object_name must be eraser or aligner")
    output_dir = config.OUTPUT_DIR / object_name
    capture_dir = output_dir / "captured_images"
    crop_dir = output_dir / "cropped_images"
    detected_dir = output_dir / "laser_detected"
    point_dir = output_dir / "laser_points"
    # Remove only previously generated sequence files for this same object.
    for folder in (capture_dir, crop_dir, detected_dir, point_dir):
        if folder.exists():
            pattern = "image_*.txt" if folder == point_dir else "image_*.jpg"
            for old_file in folder.glob(pattern):
                old_file.unlink()
    model = make_eraser() if object_name == "eraser" else make_aligner()
    images = generate_scan_images(model, capture_dir, angle_step_deg=angle_step_deg)
    # The full-frame ROI deliberately runs synthetic frames through crop.py too.
    width, height = 240, 180
    crop_images(capture_dir, crop_dir, roi=(0, 0, width, height))
    process_folder(crop_dir, point_dir, detected_dir)
    coordinate_files = sorted(point_dir.glob("*.txt"))
    if not coordinate_files:
        raise RuntimeError("Simulation found no coordinate files")
    counts = [np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2).shape[0]
              for path in coordinate_files]
    if not any(counts):
        raise RuntimeError("No red laser pixels were detected; check the synthetic image settings")
    tri = _triangulation_module()
    xyz = tri.convert_folder(point_dir, output_dir / "3D_points.txt",
        approximate=True, angles_file=output_dir / "rotation_angles.csv",
        pixel_scale=70.0, image_center=(width/2, height/2), base_radius=1.2)
    xyz = save_cloud(xyz, output_dir, ply_name="point_cloud.ply")
    mesh = build_mesh(output_dir / "3D_points.txt",
                      output_dir / "3D_object.obj", poisson_depth=7)
    print(f"SIMULATED {object_name.upper()} PROTOTYPE; coordinates are approximate.")
    print(f"Generated {len(images)} images; detected {sum(counts)} laser pixels; reconstructed {len(xyz)} points.")
    print(f"Outputs: {output_dir}")
    if show:
        _show_demo(images[0], detected_dir / images[0].name,
                   output_dir / "3D_points.txt", mesh)
    return xyz, mesh

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Run offline pipeline using captured_images/")
    run.add_argument("--roi", nargs=4, type=int, metavar=("X","Y","W","H"))
    run.add_argument("--calibrated", action="store_true")
    run.add_argument("--show", action="store_true")
    run.add_argument("--mesh", action="store_true")
    demo = sub.add_parser("demo", help="Run a simulated eraser or aligner scan")
    demo.add_argument("--object", choices=("eraser", "aligner"), default="eraser")
    demo.add_argument("--step", type=int, default=3, help="Turntable rotation step in degrees (default: 3)")
    demo.add_argument("--show", action="store_true", help="Display the detected image, point cloud, and mesh")
    sub.add_parser("crop", help="Select and apply a crop")
    sub.add_parser("detect", help="Detect laser and extract coordinates")
    sub.add_parser("mesh", help="Build OBJ/PLY from existing point file")
    args = parser.parse_args()
    try:
        if args.command == "run":
            run_pipeline(args.roi, args.calibrated, args.show, args.mesh)
        elif args.command == "demo":
            run_demo(args.object, args.show, args.step)
        elif args.command == "crop":
            crop_images(config.CAPTURED_DIR, config.CROP_DIR, roi_file=config.ROI_FILE, interactive=True)
        elif args.command == "detect":
            process_folder(config.CROP_DIR, config.POINTS_DIR, config.DETECTED_DIR)
        elif args.command == "mesh":
            build_mesh(config.OUTPUT_DIR / "3D_points.txt", config.OUTPUT_DIR / "3D_object.obj", config.OUTPUT_DIR / "3D_object.ply")
    except (FileNotFoundError, ValueError, RuntimeError, OSError) as exc:
        parser.error(str(exc))

if __name__ == "__main__":
    main()
