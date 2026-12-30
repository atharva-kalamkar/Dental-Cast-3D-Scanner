"""Detect the red laser stripe with both red HSV hue ranges."""
from pathlib import Path
import cv2
import numpy as np

def detect_laser(image, min_area=2):
    if image is None or image.size == 0:
        raise ValueError("Image is empty or invalid")
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    low_red = cv2.inRange(hsv, np.array([0, 70, 100]), np.array([12, 255, 255]))
    high_red = cv2.inRange(hsv, np.array([168, 70, 100]), np.array([180, 255, 255]))
    mask = cv2.bitwise_or(low_red, high_red)
    mask = cv2.medianBlur(mask, 3)
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
    clean = np.zeros_like(mask)
    for i in range(1, count):
        if stats[i, cv2.CC_STAT_AREA] >= min_area:
            clean[labels == i] = 255
    return clean

def detect_laser_line(image_path, output_path=None):
    img = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Cannot read image: {image_path}")
    mask = detect_laser(img)
    ys, xs = np.where(mask > 0)
    points = np.column_stack((xs, ys)).astype(int)
    if output_path:
        marked = img.copy()
        if len(points):
            marked[ys, xs] = (0, 255, 0)
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(output_path), marked)
    return points

def process_folder(input_folder, output_folder):
    source, target = Path(input_folder), Path(output_folder)
    if not source.is_dir():
        raise FileNotFoundError(source)
    target.mkdir(parents=True, exist_ok=True)
    result = {}
    for path in sorted(p for p in source.iterdir() if p.suffix.lower() in {'.png','.jpg','.jpeg','.bmp'}):
        img = cv2.imread(str(path))
        if img is None:
            continue
        mask = detect_laser(img)
        ys, xs = np.where(mask > 0)
        marked = img.copy()
        marked[ys, xs] = (0, 255, 0)
        cv2.imwrite(str(target / path.name), marked)
        result[path.name] = np.column_stack((xs, ys)).astype(int)
    return result
