"""Select and apply a common image crop."""
import json
from pathlib import Path
import cv2

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}

def crop_images(input_folder, output_folder, roi=None, roi_file=None, interactive=False):
    source, target = Path(input_folder), Path(output_folder)
    files = sorted(p for p in source.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_SUFFIXES) if source.is_dir() else []
    if not files:
        raise FileNotFoundError(f"No supported images found in {source}")
    if roi is None and roi_file and Path(roi_file).exists():
        roi = tuple(json.loads(Path(roi_file).read_text(encoding="utf-8")))
    if roi is None and interactive:
        reference = cv2.imread(str(files[0]))
        if reference is None:
            raise ValueError(f"Cannot read reference image: {files[0]}")
        roi = tuple(map(int, cv2.selectROI("Select crop area", reference, False, True)))
        cv2.destroyAllWindows()
    if roi is None or len(roi) != 4:
        raise ValueError("Provide ROI (x, y, width, height), an ROI file, or interactive=True")
    x, y, w, h = map(int, roi)
    if min(x, y) < 0 or min(w, h) <= 0:
        raise ValueError("ROI coordinates must be non-negative and size must be positive")
    target.mkdir(parents=True, exist_ok=True)
    if roi_file:
        Path(roi_file).write_text(json.dumps([x, y, w, h]), encoding="utf-8")
    saved = []
    for path in files:
        img = cv2.imread(str(path))
        if img is None:
            continue
        if x + w > img.shape[1] or y + h > img.shape[0]:
            raise ValueError(f"ROI exceeds image bounds: {path.name}")
        out = target / path.name
        if not cv2.imwrite(str(out), img[y:y+h, x:x+w]):
            raise OSError(f"Could not save {out}")
        saved.append(out)
    return saved

if __name__ == "__main__":
    import config
    print(f"Cropped {len(crop_images(config.CAPTURED_DIR, config.CROP_DIR, roi_file=config.ROI_FILE, interactive=True))} images")
