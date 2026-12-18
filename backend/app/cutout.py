from typing import Optional

from PIL import Image
from rembg import remove


def remove_background(image: Image.Image, session: Optional[object] = None) -> Image.Image:
    """
    Remove background from an image, trim transparent padding, and return a clean RGBA cutout.
    """
    cutout = remove(image, session=session) if session is not None else remove(image)
    if cutout.mode != "RGBA":
        cutout = cutout.convert("RGBA")

    bbox = cutout.getbbox()
    if bbox:
        cutout = cutout.crop(bbox)

    return cutout
