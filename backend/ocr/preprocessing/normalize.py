
import numpy as np
from PIL import Image, ImageOps


def normalize(img: Image.Image, long_side: int) -> np.ndarray:
    """
    Fix phone rotation, convert to RGB, and shrink oversized images.

    Returns an RGB NumPy array.
    EXIF metadata, including GPS information, is discarded.
    """
    # Correct image orientation using EXIF information
    img = ImageOps.exif_transpose(img)

    # Convert image to RGB format
    img = img.convert("RGB")

    # Calculate resizing scale
    scale = long_side / max(img.size)

    # Resize only if the image is larger than the allowed size
    if scale < 1:
        new_size = (
            round(img.width * scale),
            round(img.height * scale),
        )
        img = img.resize(new_size, Image.Resampling.LANCZOS)

    # Convert image into a NumPy array
    return np.array(img)
