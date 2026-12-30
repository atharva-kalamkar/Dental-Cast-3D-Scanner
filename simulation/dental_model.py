"""Simple surface samples for the two undergraduate scanner demo objects."""
import numpy as np

def make_eraser():
    """Make the six faces of a small rectangular eraser in simulation units."""
    x = np.linspace(-0.8, 0.8, 35)
    y = np.linspace(-0.22, 0.22, 12)
    z = np.linspace(-0.4, 0.4, 22)
    xx, yy = np.meshgrid(x, y)
    xx2, zz = np.meshgrid(x, z)
    yy2, zz2 = np.meshgrid(y, z)
    faces = [
        np.column_stack((xx2.ravel(), np.full(xx2.size, -0.22), zz.ravel())),
        np.column_stack((xx2.ravel(), np.full(xx2.size, 0.22), zz.ravel())),
        np.column_stack((np.full(yy2.size, -0.8), yy2.ravel(), zz2.ravel())),
        np.column_stack((np.full(yy2.size, 0.8), yy2.ravel(), zz2.ravel())),
        np.column_stack((xx.ravel(), yy.ravel(), np.full(xx.size, -0.4))),
        np.column_stack((xx.ravel(), yy.ravel(), np.full(xx.size, 0.4))),
    ]
    return np.vstack(faces).astype(float)

def make_aligner():
    """Make a shallow U-shaped tray with a raised rim, not anatomical teeth."""
    arc = np.linspace(-2.1, 2.1, 100)
    radius = np.linspace(1.0, 1.45, 18)
    a, r = np.meshgrid(arc, radius, indexing="ij")
    # Tray floor is a curved band.
    floor = np.column_stack((r.ravel()*np.sin(a.ravel()),
                             np.full(a.size, -0.18),
                             r.ravel()*np.cos(a.ravel())))
    # Two raised curved edges form the simple aligner rim.
    edge_a, edge_y = np.meshgrid(arc, np.linspace(-0.18, 0.18, 12), indexing="ij")
    rims = []
    for edge_radius in (1.0, 1.45):
        rims.append(np.column_stack((edge_radius*np.sin(edge_a.ravel()),
                                     edge_y.ravel(),
                                     edge_radius*np.cos(edge_a.ravel()))))
    return np.vstack([floor, *rims]).astype(float)
