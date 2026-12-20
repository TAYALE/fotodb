from src.fotodb.db.models import Photo
from src.fotodb.metadata.geocoder import _parse_nominatim


def test_parse_nominatim_town_and_country():
    data = {"address": {"country_code": "us", "country": "Verenigde Staten",
                        "town": "West Yellowstone", "state": "Montana"}}
    iso, location, country_nl = _parse_nominatim(data)
    assert iso == "US"
    assert location == "West Yellowstone"
    assert country_nl == "Verenigde Staten"


def test_parse_nominatim_national_park_preferred_over_county():
    data = {"address": {"country_code": "us", "national_park": "Yellowstone National Park",
                        "county": "Park County"}}
    iso, location, _ = _parse_nominatim(data)
    assert iso == "US"
    assert location == "Yellowstone National Park"


def test_parse_nominatim_empty():
    assert _parse_nominatim({}) == (None, None, None)


def test_photo_insert_sql_includes_country_location():
    photo = Photo(file_path="/p/a.jpg", file_name="a.jpg", file_hash="h",
                  gps_latitude=44.0, gps_longitude=-110.0, country="US",
                  location="Yellowstone National Park")
    sql, params = photo.to_insert_sql()
    assert "country" in sql and "location" in sql
    assert "US" in params and "Yellowstone National Park" in params


def test_cache_is_bounded(monkeypatch):
    import src.fotodb.metadata.geocoder as geo
    monkeypatch.setattr(geo, "MAX_CACHE_SIZE", 3)
    monkeypatch.setattr(geo, "MIN_INTERVAL", 0)
    geo._cache.clear()

    class FakeResp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"address": {"country_code": "nl", "country": "Nederland", "town": "X"}}'

    monkeypatch.setattr(geo.urllib.request, "urlopen", lambda req, timeout=0: FakeResp())
    for i in range(10):
        geo.reverse_geocode(50.0 + i * 0.001, 4.0)
    assert len(geo._cache) <= 3
    geo._cache.clear()
