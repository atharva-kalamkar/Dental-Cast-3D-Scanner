import importlib.util
import numpy as np
import cv2
from crop import crop_images
from extract import detect_laser
from points import extract_points
from main import filter_points, save_cloud
from plot import load_points

SPEC = importlib.util.spec_from_file_location("triangulation", "2dto3d.py")
tri = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tri)

def test_laser_detection_and_xy_order():
    image = np.zeros((30, 40, 3), np.uint8)
    cv2.line(image, (7, 12), (25, 12), (0, 0, 255), 2)
    mask = detect_laser(image)
    points = extract_points(image)
    assert mask[12, 10] > 0
    assert len(points) > 0
    assert np.median(points[:, 1]) == 12
    assert points[:, 0].min() <= 8 and points[:, 0].max() >= 24

def test_crop_and_invalid_image(tmp_path):
    source, target = tmp_path / "in", tmp_path / "out"
    source.mkdir()
    image = np.zeros((20, 30, 3), np.uint8)
    cv2.imwrite(str(source / "frame.png"), image)
    (source / "bad.jpg").write_text("not an image")
    saved = crop_images(source, target, roi=(3, 4, 10, 8))
    assert len(saved) == 1
    assert cv2.imread(str(saved[0])).shape[:2] == (8, 10)

def test_angle_and_triangulation():
    assert np.isclose(tri.image_angle("frame_090.png", 0), np.pi/2)
    p = tri.triangulate_pixel(10, 20, approximate_angle_deg=0, approximate_depth=5)
    assert np.allclose(p, [10, 20, 5])
    k = np.eye(3)
    plane = (0, 0, 1, -4)
    assert np.allclose(tri.triangulate_pixel(2, 3, k, plane), [8, 12, 4])

def test_cloud_filter_save_load(tmp_path):
    points = np.array([[0,0,0], [1,0,0], [0,1,0], [1,1,0], [np.nan,2,3]])
    clean = filter_points(points)
    assert len(clean) == 4
    save_cloud(clean, tmp_path)
    assert np.allclose(load_points(tmp_path / "3D_points.txt"), clean)
    assert "element vertex 4" in (tmp_path / "3D_points.ply").read_text()

def test_convert_folder(tmp_path):
    (tmp_path / "image_000.txt").write_text("x,y\n10,20\n", encoding="utf-8")
    out = tmp_path / "cloud.txt"
    cloud = tri.convert_folder(tmp_path, out, approximate=True)
    assert cloud.shape == (1, 3)
    assert out.exists()

def test_mesh_smoke_on_synthetic_cloud(tmp_path):
    from mesh import build_mesh
    angles = np.linspace(0, 2*np.pi, 20, endpoint=False)
    heights = np.linspace(-1, 1, 8)
    points = np.array([[np.sqrt(1-z*z)*np.cos(a), np.sqrt(1-z*z)*np.sin(a), z]
                       for z in heights for a in angles])
    cloud = tmp_path / "sphere.txt"
    np.savetxt(cloud, points, delimiter=",", header="x,y,z", comments="")
    obj = tmp_path / "sphere.obj"
    mesh = build_mesh(cloud, obj, poisson_depth=5)
    assert obj.exists()
    assert len(mesh.triangles) > 0
