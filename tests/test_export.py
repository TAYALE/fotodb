from src.fotodb.export.html import render_html


def _sample_photo():
    return {
        "id": 1,
        "file_name": "sunset <b>.jpg",
        "file_path": "/photos/sunset.jpg",
        "taken_at": "2024-06-15 20:30:00",
        "camera_make": "Canon",
        "camera_model": "EOS R5",
        "lens_model": None,
        "iso": 100,
        "aperture": 2.8,
        "shutter_speed": "1/250",
        "focal_length": 35.0,
        "gps_latitude": 52.0,
        "gps_longitude": 4.0,
        "description": "A sunset over the ocean",
        "thumbnail": b"\xff\xd8\xff fake-jpeg",
        "persons": [
            {"photo_id": 1, "name": "Alice Smith", "area_x": 0.25, "area_y": 0.3, "area_w": 0.1, "area_h": 0.12},
        ],
        "subjects": ["hond", "strand"],
    }


def test_render_html_embeds_thumbnail_and_escapes():
    page = render_html([_sample_photo()])
    assert "data:image/jpeg;base64," in page
    assert "sunset &lt;b&gt;.jpg" in page
    assert "A sunset over the ocean" in page
    assert "Alice Smith" in page
    assert "hond, strand" in page
    assert "EOS R5" in page
    assert "1 photos" in page


def test_render_html_no_thumbnail():
    photo = _sample_photo()
    photo["thumbnail"] = None
    page = render_html([photo])
    assert '<img src=""' in page
    assert "data:image" not in page


def test_render_html_empty():
    page = render_html([])
    assert "0 photos" in page
