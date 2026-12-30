"""Fixed-coordinate cropping helper retained for the original workflow."""
from crop import crop_images

def crop_fixed(input_folder="360", output_folder="cropped", roi=(400, 100, 500, 600)):
    return crop_images(input_folder, output_folder, roi=roi)

if __name__ == "__main__":
    print(f"Saved {len(crop_fixed())} crops")
