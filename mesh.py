"""Optional Open3D point-cloud filtering, PLY export, and Poisson mesh."""
from pathlib import Path
import numpy as np
from plot import load_points

def build_mesh(points_file, output_obj, output_ply=None, voxel_size=None, poisson_depth=8):
    try:
        import open3d as o3d
    except ImportError as exc:
        raise RuntimeError("Mesh generation requires Open3D; install requirements.txt") from exc
    points = load_points(points_file)
    if len(points) < 4:
        raise ValueError("At least four valid points are required for mesh reconstruction")
    cloud = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(points))
    if voxel_size is not None and voxel_size > 0:
        cloud = cloud.voxel_down_sample(float(voxel_size))
    if len(cloud.points) < 4:
        raise ValueError("Too few points remain after downsampling")
    cloud.estimate_normals(search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=max(np.ptp(points, axis=0).max()*0.03, 1e-6), max_nn=30))
    cloud.orient_normals_consistent_tangent_plane(min(30, len(cloud.points)-1))
    mesh, density = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(cloud, depth=int(poisson_depth))
    density = np.asarray(density)
    if len(density):
        mesh.remove_vertices_by_mask(density < np.quantile(density, 0.02))
    mesh.remove_degenerate_triangles(); mesh.remove_duplicated_triangles(); mesh.remove_unreferenced_vertices()
    obj = Path(output_obj); obj.parent.mkdir(parents=True, exist_ok=True)
    if not o3d.io.write_triangle_mesh(str(obj), mesh):
        raise OSError(f"Could not write {obj}")
    if output_ply:
        ply = Path(output_ply); ply.parent.mkdir(parents=True, exist_ok=True)
        o3d.io.write_triangle_mesh(str(ply), mesh)
    return mesh

if __name__ == "__main__":
    import config
    build_mesh(config.OUTPUT_DIR / "3D_points.txt", config.OUTPUT_DIR / "3D_object.obj", config.OUTPUT_DIR / "3D_object.ply")
