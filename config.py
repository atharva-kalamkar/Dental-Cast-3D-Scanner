"""Paths and explicitly uncalibrated scanner settings."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CAPTURED_DIR = ROOT / "captured_images"
CROP_DIR = ROOT / "360_crop"
DETECTED_DIR = ROOT / "laser_detected"
POINTS_DIR = ROOT / "laser_points"
OUTPUT_DIR = ROOT / "output"
ROI_FILE = ROOT / "crop_coords.txt"

# Set these only from real calibration. None prevents false metric claims.
CAMERA_MATRIX = None
LASER_PLANE = None  # (nx, ny, nz, d), plane equation n dot X + d = 0
APPROX_LASER_ANGLE_DEG = 44.0
APPROX_DEPTH = 1.0
ANGLE_STEP_DEG = 1.0
