import io
import os

from PIL import Image, ImageFile
from dotenv import load_dotenv

load_dotenv()

ImageFile.LOAD_TRUNCATED_IMAGES = True

THUMBNAIL_SIZE = int(os.getenv("THUMBNAIL_SIZE", "640"))


def generate_thumbnail(file_path: str, size: int = THUMBNAIL_SIZE) -> bytes:
    with Image.open(file_path) as img:
        img = img.convert("RGB")
        img.thumbnail((size, size), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=85)
    return buf.getvalue()
