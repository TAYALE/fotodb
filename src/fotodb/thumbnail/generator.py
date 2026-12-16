import os
from pathlib import Path

from PIL import Image
from dotenv import load_dotenv

load_dotenv()

THUMBNAIL_DIR = os.getenv("THUMBNAIL_DIR", "./thumbnails")
THUMBNAIL_SIZE = int(os.getenv("THUMBNAIL_SIZE", "256"))


def generate_thumbnail(file_path: str, output_dir: str = THUMBNAIL_DIR) -> str:
    os.makedirs(output_dir, exist_ok=True)

    name = Path(file_path).stem
    thumb_path = os.path.join(output_dir, f"{name}_thumb.jpg")

    with Image.open(file_path) as img:
        img = img.convert("RGB")
        img.thumbnail((THUMBNAIL_SIZE, THUMBNAIL_SIZE), Image.LANCZOS)
        img.save(thumb_path, "JPEG", quality=85)

    return thumb_path
