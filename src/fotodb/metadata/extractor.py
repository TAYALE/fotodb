import os
from datetime import datetime
from pathlib import Path
from typing import Optional

import piexif
from PIL import Image

from ..db.models import Person, Photo
from .xmp import parse_people_tags, read_xmp_packet


def _parse_exif_datetime(value: bytes) -> Optional[datetime]:
    try:
        return datetime.strptime(value.decode("ascii"), "%Y:%m:%d %H:%M:%S")
    except (ValueError, AttributeError):
        return None


def _to_float(value) -> Optional[float]:
    try:
        if isinstance(value, tuple):
            num, den = value
            return num / den if den else None
        return float(value)
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _to_rational_str(value) -> Optional[str]:
    try:
        if isinstance(value, tuple):
            num, den = value
            return f"{num}/{den}"
        return str(value)
    except Exception:
        return None


def extract_metadata(file_path: str, file_hash: str) -> Photo:
    path = Path(file_path)
    stat = path.stat()

    photo = Photo(
        file_path=str(path.resolve()),
        file_name=path.name,
        file_size=stat.st_size,
        file_hash=file_hash,
    )

    try:
        with Image.open(file_path) as img:
            photo.mime_type = img.format and f"image/{img.format.lower()}"
            photo.width, photo.height = img.size
            exif_data = img._getexif() if hasattr(img, "_getexif") else None
    except Exception:
        exif_data = None

    if exif_data is None:
        try:
            exif_data = piexif.load(file_path)
        except Exception:
            exif_data = None

    if exif_data:
        zeroth = exif_data.get("0th", {})
        exif = exif_data.get("Exif", {})
        gps = exif_data.get("GPS", {})

        photo.camera_make = zeroth.get(piexif.ImageIFD.Make, b"").decode("ascii", "ignore") or None
        photo.camera_model = zeroth.get(piexif.ImageIFD.Model, b"").decode("ascii", "ignore") or None
        photo.lens_model = exif.get(piexif.ExifIFD.LensModel, b"").decode("ascii", "ignore") or None

        dt_bytes = exif.get(piexif.ExifIFD.DateTimeOriginal) or zeroth.get(piexif.ImageIFD.DateTime)
        if dt_bytes:
            photo.taken_at = _parse_exif_datetime(dt_bytes)

        photo.iso = exif.get(piexif.ExifIFD.ISOSpeedRatings)
        if isinstance(photo.iso, tuple):
            photo.iso = photo.iso[0] if photo.iso else None

        photo.aperture = _to_float(exif.get(piexif.ExifIFD.FNumber))
        photo.shutter_speed = _to_rational_str(exif.get(piexif.ExifIFD.ExposureTime))
        photo.focal_length = _to_float(exif.get(piexif.ExifIFD.FocalLength))

        lat = gps.get(piexif.GPSIFD.GPSLatitude)
        lat_ref = gps.get(piexif.GPSIFD.GPSLatitudeRef, b"N").decode("ascii", "ignore")
        if lat:
            deg = _to_float(lat[0]) or 0.0
            minutes = _to_float(lat[1]) or 0.0
            seconds = _to_float(lat[2]) or 0.0
            photo.gps_latitude = deg + minutes / 60 + seconds / 3600
            if lat_ref == "S":
                photo.gps_latitude = -photo.gps_latitude

        lon = gps.get(piexif.GPSIFD.GPSLongitude)
        lon_ref = gps.get(piexif.GPSIFD.GPSLongitudeRef, b"E").decode("ascii", "ignore")
        if lon:
            deg = _to_float(lon[0]) or 0.0
            minutes = _to_float(lon[1]) or 0.0
            seconds = _to_float(lon[2]) or 0.0
            photo.gps_longitude = deg + minutes / 60 + seconds / 3600
            if lon_ref == "W":
                photo.gps_longitude = -photo.gps_longitude

    xmp = read_xmp_packet(file_path)
    if xmp:
        photo.persons = [
            Person(name=p.name, area_x=p.area_x, area_y=p.area_y, area_w=p.area_w, area_h=p.area_h)
            for p in parse_people_tags(xmp)
        ]

    return photo
