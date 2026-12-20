from datetime import datetime

from src.fotodb.db.models import Person, Photo, Subject, is_photo_complete, should_stop_processing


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
        thumbnail=b"\xff\xd8\xff jpeg-bytes",
    )
    sql, params = photo.to_insert_sql()
    assert "INSERT INTO photos" in sql
    assert "ON DUPLICATE KEY UPDATE" in sql
    assert params[0] == "/photos/sunset.jpg"
    assert params[1] == "sunset.jpg"
    assert params[19] == "A sunset over the ocean"


def test_photo_minimal():
    photo = Photo(file_path="/p.jpg", file_name="p.jpg")
    sql, params = photo.to_insert_sql()
    assert params[0] == "/p.jpg"
    assert params[2] is None


def test_is_photo_complete():
    assert is_photo_complete(None) is False
    assert is_photo_complete((1, b"img", "a desc", None, None, None, None), True, True) is True
    assert is_photo_complete((1, None, "a desc", None, None, None, None), True, True) is False
    assert is_photo_complete((1, b"img", None, None, None, None, None), True, True) is False
    assert is_photo_complete((1, None, None, None, None, None, None), False, False) is True
    assert is_photo_complete((1, None, "a desc", None, None, None, None), False, True) is True
    assert is_photo_complete((1, b"img", None, None, None, None, None), True, False) is True
    # FR-015: GPS present but country/location missing -> not complete
    assert is_photo_complete((1, b"img", "d", 44.0, -110.0, None, None), True, True) is False
    assert is_photo_complete((1, b"img", "d", 44.0, -110.0, "US", None), True, True) is False
    assert is_photo_complete((1, b"img", "d", 44.0, -110.0, "US", "Yellowstone"), True, True) is True


def test_should_stop_processing():
    assert should_stop_processing(0, None) is False
    assert should_stop_processing(999, None) is False
    assert should_stop_processing(0, 10) is False
    assert should_stop_processing(9, 10) is False
    assert should_stop_processing(10, 10) is True
    assert should_stop_processing(11, 10) is True


def test_person_insert_sql():
    person = Person(name="Alice Smith", area_x=0.25, area_y=0.3, area_w=0.1, area_h=0.12)
    sql, params = person.to_insert_sql(42)
    assert "INSERT INTO photo_persons" in sql
    assert params == (42, "Alice Smith", 0.25, 0.3, 0.1, 0.12)


def test_subject_insert_sql():
    subject = Subject(name="hond")
    sql, params = subject.to_insert_sql(7)
    assert "INSERT INTO photo_subjects" in sql
    assert params == (7, "hond")
