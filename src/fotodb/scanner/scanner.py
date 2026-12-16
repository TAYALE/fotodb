import hashlib
import os
from pathlib import Path
from typing import Iterator

from tqdm import tqdm

SUPPORTED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".tiff", ".tif",
    ".bmp", ".gif", ".webp", ".heic", ".raw", ".cr2", ".nef", ".arw",
}


def compute_file_hash(path: str, chunk_size: int = 8192) -> str:
    sha256 = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def scan_photos(source_dir: str) -> Iterator[str]:
    root = Path(source_dir)
    if not root.is_dir():
        raise NotADirectoryError(f"Not a directory: {source_dir}")

    files = [
        str(p) for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    ]
    for path in tqdm(files, desc="Scanning photos", unit="file"):
        yield path
