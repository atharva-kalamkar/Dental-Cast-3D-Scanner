"""Interactive ROI selection helper retained for the original workflow."""
import config
from crop import crop_images

def select_and_crop():
    return crop_images(config.CAPTURED_DIR, config.CROP_DIR,
                       roi_file=config.ROI_FILE, interactive=True)

if __name__ == "__main__":
    print(f"Saved {len(select_and_crop())} crops")
