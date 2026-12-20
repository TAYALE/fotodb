import json
import logging
import time
import urllib.parse
import urllib.request

logger = logging.getLogger("fotodb.geocoder")

NOMINATIM_URL = "https://nominatim.openstreetmap.org/reverse"
USER_AGENT = "fotodb/1.0 (photo archive metadata)"
MIN_INTERVAL = 1.1  # Nominatim usage policy: max 1 request/second
MAX_CACHE_SIZE = 5000  # max number of cached coordinates; oldest entries evicted first

_cache: dict[tuple[float, float], tuple] = {}
_last_call = 0.0

LOCATION_KEYS = ("village", "town", "city", "municipality", "national_park",
                 "county", "state_district", "state", "region")


def _parse_nominatim(data: dict) -> tuple[str | None, str | None, str | None]:
    address = data.get("address", {})
    iso = (address.get("country_code") or "").upper() or None
    country_name = address.get("country") or None  # localized via accept-language=nl
    location = next((address[k] for k in LOCATION_KEYS if address.get(k)), None)
    return iso, location, country_name


def reverse_geocode(lat: float, lon: float) -> tuple[str | None, str | None, str | None]:
    """Reverse geocode via Nominatim. Returns (iso_country_code, location_name, country_name_nl)."""
    key = (round(lat, 5), round(lon, 5))
    if key in _cache:
        return _cache[key]

    global _last_call
    wait = MIN_INTERVAL - (time.monotonic() - _last_call)
    if wait > 0:
        time.sleep(wait)
    _last_call = time.monotonic()

    qs = urllib.parse.urlencode({
        "lat": lat, "lon": lon, "format": "jsonv2", "zoom": 10,
        "accept-language": "nl",
    })
    req = urllib.request.Request(
        f"{NOMINATIM_URL}?{qs}", headers={"User-Agent": USER_AGENT}
    )
    logger.debug("geocoder.reverse_geocode: GET %s?%s", NOMINATIM_URL, qs)
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    result = _parse_nominatim(data)
    logger.debug("geocoder.reverse_geocode: lat=%s lon=%s -> %s", lat, lon, result)
    if len(_cache) >= MAX_CACHE_SIZE:
        _cache.clear()  # simple bound: drop oldest batch when full
    _cache[key] = result
    return result
