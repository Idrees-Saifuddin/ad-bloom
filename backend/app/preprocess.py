from PIL import Image, ImageOps


def preprocess_image(image: Image.Image, max_size: int = 1024) -> Image.Image:
    """
    Normalize orientation, ensure compatible mode, and downscale so the longest edge <= max_size.
    """
    transposed = ImageOps.exif_transpose(image)
    if transposed is None:
        raise ValueError("Unable to process image data")

    img = transposed
    if img.mode not in ("RGB", "RGBA"):
        img = img.convert("RGBA")
    else:
        img = img.copy()

    width, height = img.size
    longest_edge = max(width, height)
    if longest_edge > max_size:
        scale = max_size / float(longest_edge)
        new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
        img = img.resize(new_size, Image.Resampling.LANCZOS)

    return img
