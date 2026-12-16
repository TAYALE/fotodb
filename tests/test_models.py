from datetime import datetime

from src.fotodb.db.models import Photo


def test_photo_insert_sql():
    photo = Photo(
        file_path="/photos/sunset.jpg",
        file_name="sunset.jpg",
        file_size=1024000,
        file_hash="abc123",
        mime_type="image/jpeg",
        width=4000,
        height=3000,
        taken_at=datetime(2024, 6, 15, 20, 30, 0),
        camera_make="Canon",
        camera_model="EOS R5",
        description="A sunset over the ocean",
        thumbnail_path="/thumbnails/sunset_thumb.jpg",
    )
    sql, params = photo.to_insert_sql()
    assert "INSERT INTO photos" in sql
    assert "ON DUPLICATE KEY UPDATE" in sql
    assert params[0] == "/photos/sunset.jpg"
    assert params[1] == "sunset.jpg"
    assert params[17] == "A sunset over the ocean"


def test_photo_minimal():
    photo = Photo(file_path="/p.jpg", file_name="p.jpg")
    sql, params = photo.to_insert_sql()
    assert params[0] == "/p.jpg"
    assert params[2] is None
