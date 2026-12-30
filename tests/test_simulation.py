import csv
import importlib.util
from pathlib import Path
import cv2
import numpy as np
from crop import crop_images
from extract import detect_laser
from points import extract_points, process_folder
from main import save_cloud
from simulation.dental_model import make_eraser, make_aligner
from simulation.laser_simulator import generate_scan_images
from mesh import build_mesh

SPEC = importlib.util.spec_from_file_location(
    "prototype_triangulation", Path(__file__).resolve().parents[1] / "2dto3d.py")
tri = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tri)

def test_eraser_and_aligner_models():
    eraser, aligner = make_eraser(), make_aligner()
    assert eraser.shape[1] == aligner.shape[1] == 3
    assert np.ptp(eraser[:, 0]) > 1.5 and np.ptp(eraser[:, 1]) < 0.5
    assert np.ptp(aligner[:, 0]) > 2.0 and np.ptp(aligner[:, 2]) > 1.0
    assert aligner[:, 1].max() > aligner[:, 1].min()

def test_simple_scan_image_detection_angles_and_approximate_cloud(tmp_path):
    object_dir = tmp_path / "eraser"
    image_dir = object_dir / "captured_images"
    images = generate_scan_images(make_eraser(), image_dir,
                                  angle_step_deg=30, seed=17)
    assert len(images) == 12
    image = cv2.imread(str(images[0]))
    assert image is not None
    assert np.count_nonzero(detect_laser(image)) > 0
    assert len(extract_points(image)) > 0
    with (object_dir / "rotation_angles.csv").open(newline="", encoding="utf-8") as f:
        angles = list(csv.DictReader(f))
    assert len(angles) == 12 and angles[-1]["angle_deg"] == "330"

    crop_dir = object_dir / "cropped_images"
    crop_images(image_dir, crop_dir, roi=(0, 0, 240, 180))
    point_dir = object_dir / "laser_points"
    marked_dir = object_dir / "laser_detected"
    files = process_folder(crop_dir, point_dir, marked_dir)
    assert len(files) == 12
    cloud = tri.convert_folder(point_dir, object_dir / "3D_points.txt",
        approximate=True, angles_file=object_dir / "rotation_angles.csv",
        pixel_scale=70, image_center=(120, 90), base_radius=1.2)
    cloud = save_cloud(cloud, object_dir, ply_name="point_cloud.ply")
    assert len(cloud) > 20
    assert np.isfinite(cloud).all()
    assert (object_dir / "point_cloud.ply").exists()

def test_pixel_map_and_recorded_rotation(tmp_path):
    point_dir = tmp_path / "points"
    point_dir.mkdir()
    for index in (0, 1):
        (point_dir / f"image_{index:03d}.txt").write_text("x,y\n130,80\n", encoding="utf-8")
    angles = tmp_path / "rotation_angles.csv"
    angles.write_text("image,angle_deg\nimage_000.jpg,0\nimage_001.jpg,90\n", encoding="utf-8")
    cloud = tri.convert_folder(point_dir, tmp_path / "mapped.txt",
        approximate=True, angles_file=angles, pixel_scale=70,
        image_center=(120, 90), base_radius=1.2)
    expected_radius = 1.2 + 10/70
    assert np.allclose(cloud[0], [expected_radius, 10/70, 0])
    assert np.allclose(cloud[1], [0, 10/70, -expected_radius], atol=1e-8)

def test_obj_export_from_simple_cloud(tmp_path):
    angles = np.linspace(0, 2*np.pi, 24, endpoint=False)
    cloud = np.array([[np.cos(a), np.sin(a), y]
                      for y in np.linspace(-0.4, 0.4, 8) for a in angles])
    cloud_file = tmp_path / "3D_points.txt"
    np.savetxt(cloud_file, cloud, delimiter=",", header="x,y,z", comments="")
    obj = tmp_path / "3D_object.obj"
    mesh = build_mesh(cloud_file, obj, poisson_depth=5)
    assert obj.exists() and obj.stat().st_size > 100
    assert len(mesh.triangles) > 0
