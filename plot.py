"""Load and display a saved XYZ point cloud."""
from pathlib import Path
import numpy as np

def load_points(path):
    data = np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2)
    if data.shape[1] < 3:
        raise ValueError("Point file must contain x,y,z columns")
    points = data[:, :3]
    return points[np.isfinite(points).all(axis=1)]

def show_points(path):
    import matplotlib.pyplot as plt
    points = load_points(path)
    if not len(points):
        raise ValueError("Point cloud contains no finite points")
    fig = plt.figure()
    ax = fig.add_subplot(111, projection="3d")
    ax.scatter(points[:, 0], points[:, 1], points[:, 2], s=2, c=points[:, 2], cmap="jet")
    ax.set_xlabel("X"); ax.set_ylabel("Y"); ax.set_zlabel("Z")
    plt.show()

if __name__ == "__main__":
    import config
    show_points(config.OUTPUT_DIR / "3D_points.txt")
