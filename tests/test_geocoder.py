from src.fotodb.db.models import Photo
from src.fotodb.metadata.geocoder import _parse_nominatim


def test_parse_nominatim_town_and_country():
    data = {"address": {"country_code": "us", "town": "West Yellowstone", "state": "Montana"}}
    iso, location = _parse_nominatim(data)
    assert iso == "US"
    assert location == "West Yellowstone"


def test_parse_nominatim_national_park_preferred_over_county():
    data = {"address": {"country_code": "us", "national_park": "Yellowstone National Park",
                        "county": "Park County"}}
    iso, location = _parse_nominatim(data)
    assert iso == "US"
    assert location == "Yellowstone National Park"


def test_parse_nominatim_empty():
    assert _parse_nominatim({}) == (None, None)


def test_photo_insert_sql_includes_country_location():
    photo = Photo(file_path="/p/a.jpg", file_name="a.jpg", file_hash="h",
                  gps_latitude=44.0, gps_longitude=-110.0, country="US",
                  location="Yellowstone National Park")
    sql, params = photo.to_insert_sql()
    assert "country" in sql and "location" in sql
    assert "US" in params and "Yellowstone National Park" in params
