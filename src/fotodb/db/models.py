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
    description: Optional[str] = None
    thumbnail_path: Optional[str] = None
    id: Optional[int] = field(default=None)

    def to_insert_sql(self) -> tuple[str, tuple]:
        sql = """
            INSERT INTO photos (
                file_path, file_name, file_size, file_hash, mime_type,
                width, height, taken_at, camera_make, camera_model, lens_model,
                iso, aperture, shutter_speed, focal_length,
                gps_latitude, gps_longitude, description, thumbnail_path
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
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
                description = VALUES(description),
                thumbnail_path = VALUES(thumbnail_path)
        """
        params = (
            self.file_path, self.file_name, self.file_size, self.file_hash,
            self.mime_type, self.width, self.height, self.taken_at,
            self.camera_make, self.camera_model, self.lens_model,
            self.iso, self.aperture, self.shutter_speed, self.focal_length,
            self.gps_latitude, self.gps_longitude, self.description,
            self.thumbnail_path,
        )
        return sql, params
