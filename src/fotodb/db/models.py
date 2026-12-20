from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Photo:
    file_path: str
    file_name: str
    file_size: Optional[int] = None
    file_hash: Optional[str] = None
    mime_type: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    taken_at: Optional[datetime] = None
    camera_make: Optional[str] = None
    camera_model: Optional[str] = None
    lens_model: Optional[str] = None
    iso: Optional[int] = None
    aperture: Optional[float] = None
    shutter_speed: Optional[str] = None
    focal_length: Optional[float] = None
    gps_latitude: Optional[float] = None
    gps_longitude: Optional[float] = None
    country: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    thumbnail: Optional[bytes] = None
    id: Optional[int] = field(default=None)
    persons: list = field(default_factory=list)
    subjects: list = field(default_factory=list)

    def to_insert_sql(self) -> tuple[str, tuple]:
        sql = """
            INSERT INTO photos (
                file_path, file_name, file_size, file_hash, mime_type,
                width, height, taken_at, camera_make, camera_model, lens_model,
                iso, aperture, shutter_speed, focal_length,
                gps_latitude, gps_longitude, country, location, description, thumbnail
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                file_size = VALUES(file_size),
                file_hash = VALUES(file_hash),
                mime_type = VALUES(mime_type),
                width = VALUES(width),
                height = VALUES(height),
                taken_at = VALUES(taken_at),
                camera_make = VALUES(camera_make),
                camera_model = VALUES(camera_model),
                lens_model = VALUES(lens_model),
                iso = VALUES(iso),
                aperture = VALUES(aperture),
                shutter_speed = VALUES(shutter_speed),
                focal_length = VALUES(focal_length),
                gps_latitude = VALUES(gps_latitude),
                gps_longitude = VALUES(gps_longitude),
                country = VALUES(country),
                location = VALUES(location),
                description = VALUES(description),
                thumbnail = VALUES(thumbnail)
        """
        params = (
            self.file_path, self.file_name, self.file_size, self.file_hash,
            self.mime_type, self.width, self.height, self.taken_at,
            self.camera_make, self.camera_model, self.lens_model,
            self.iso, self.aperture, self.shutter_speed, self.focal_length,
            self.gps_latitude, self.gps_longitude, self.country, self.location,
            self.description, self.thumbnail,
        )
        return sql, params


def should_stop_processing(processed: int, max_photos: Optional[int]) -> bool:
    """True when the per-run cap is reached. max_photos=None means unlimited (-a/--all)."""
    return max_photos is not None and processed >= max_photos


def is_photo_complete(row, with_thumbnails: bool = False, with_descriptions: bool = False) -> bool:
    """row is (id, thumbnail, description, gps_lat, gps_lon, country, location) or None.

    A photo with GPS but without country/location is NOT complete (FR-015)."""
    if row is None:
        return False
    has_thumbnail, has_description = row[1], row[2]
    gps_lat, gps_lon, country, location = row[3], row[4], row[5], row[6]
    if with_thumbnails and has_thumbnail is None:
        return False
    if with_descriptions and has_description is None:
        return False
    if gps_lat is not None and gps_lon is not None and (country is None or location is None):
        return False
    return True
    return True


@dataclass
class Person:
    name: str
    area_x: float = 0.0
    area_y: float = 0.0
    area_w: float = 0.0
    area_h: float = 0.0

    def to_insert_sql(self, photo_id: int) -> tuple[str, tuple]:
        sql = (
            "INSERT INTO photo_persons (photo_id, name, area_x, area_y, area_w, area_h) "
            "VALUES (%s, %s, %s, %s, %s, %s)"
        )
        return sql, (photo_id, self.name, self.area_x, self.area_y, self.area_w, self.area_h)


@dataclass
class Subject:
    name: str

    def to_insert_sql(self, photo_id: int) -> tuple[str, tuple]:
        sql = "INSERT INTO photo_subjects (photo_id, subject) VALUES (%s, %s)"
        return sql, (photo_id, self.name)
