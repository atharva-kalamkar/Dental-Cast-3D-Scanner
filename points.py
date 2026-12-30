"""Save laser pixel coordinates as (x, y), one file per image."""
from pathlib import Path
import cv2
import numpy as np
from extract import detect_laser

def extract_points(image):
    mask = detect_laser(image)
    y, x = np.where(mask > 0)
    return np.column_stack((x, y)).astype(int)

def process_folder(input_folder, output_folder, detected_folder=None):
    src, dst = Path(input_folder), Path(output_folder)
    if not src.is_dir():
        raise FileNotFoundError(src)
    dst.mkdir(parents=True, exist_ok=True)
    if detected_folder:
        Path(detected_folder).mkdir(parents=True, exist_ok=True)
    outputs = []
    for path in sorted(p for p in src.iterdir() if p.suffix.lower() in {'.png','.jpg','.jpeg','.bmp'}):
        image = cv2.imread(str(path))
        if image is None:
            continue
        xy = extract_points(image)
        point_path = dst / f"{path.stem}.txt"
        np.savetxt(point_path, xy, delimiter=",", fmt="%d", header="x,y", comments="")
        outputs.append(point_path)
        if detected_folder:
            mask = detect_laser(image)
            marked = image.copy()
            marked[mask > 0] = (0, 255, 0)
            cv2.imwrite(str(Path(detected_folder) / path.name), marked)
    return outputs
