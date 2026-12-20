import base64
import html
from typing import Optional

from ..db.connection import get_connection

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>fotodb export</title>
<style>
body {{ font-family: sans-serif; margin: 2em; background: #fafafa; }}
h1 {{ font-size: 1.4em; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 1em; }}
.card {{ background: #fff; border: 1px solid #ddd; border-radius: 8px; padding: 0.8em; }}
.card img {{ width: 100%; border-radius: 4px; background: #eee; }}
.meta {{ font-size: 0.8em; color: #444; margin-top: 0.5em; }}
.meta div {{ margin: 0.1em 0; }}
.desc {{ font-size: 0.85em; margin-top: 0.4em; }}
.persons {{ font-size: 0.8em; color: #06c; margin-top: 0.3em; }}
</style>
</head>
<body>
<h1>fotodb export &mdash; {count} photos</h1>
<div class="grid">
{cards}
</div>
</body>
</html>
"""

CARD = """<div class="card">
<img src="{img}" alt="{name}">
<div class="meta">
<div><b>{name}</b></div>
<div>taken: {taken_at}</div>
<div>camera: {camera}</div>
<div>exposure: ISO {iso}, f/{aperture}, {shutter}, {focal}mm</div>
<div>gps: {gps}</div>
<div>locatie: {location}</div>
</div>
<div class="desc">{description}</div>
<div class="persons">{persons}</div>
<div class="persons">onderwerpen: {subjects}</div>
</div>"""


def fetch_photos(max_photos: Optional[int]) -> list[dict]:
    sql = (
        "SELECT id, file_name, file_path, taken_at, camera_make, camera_model, lens_model, "
        "iso, aperture, shutter_speed, focal_length, gps_latitude, gps_longitude, "
        "country, location, description, thumbnail FROM photos ORDER BY taken_at DESC"
    )
    params: tuple = ()
    if max_photos is not None:
        sql += " LIMIT %s"
        params = (max_photos,)
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        photos = cursor.fetchall()
        persons = []
        subjects = []
        if photos:
            ids = [p["id"] for p in photos]
            placeholders = ",".join(["%s"] * len(ids))
            cursor.execute(
                "SELECT photo_id, name, area_x, area_y, area_w, area_h FROM photo_persons "
                f"WHERE photo_id IN ({placeholders})",
                ids,
            )
            persons = cursor.fetchall()
            cursor.execute(
                "SELECT photo_id, subject FROM photo_subjects "
                f"WHERE photo_id IN ({placeholders})",
                ids,
            )
            subjects = cursor.fetchall()
        cursor.close()
    by_photo: dict[int, list] = {}
    for p in persons:
        by_photo.setdefault(p["photo_id"], []).append(p)
    for photo in photos:
        photo["persons"] = by_photo.get(photo["id"], [])
    by_subject: dict[int, list] = {}
    for s in subjects:
        by_subject.setdefault(s["photo_id"], []).append(s["subject"])
    for photo in photos:
        photo["subjects"] = by_subject.get(photo["id"], [])
    return photos


def _thumb_data_uri(thumbnail) -> str:
    if not thumbnail:
        return ""
    return "data:image/jpeg;base64," + base64.b64encode(bytes(thumbnail)).decode("ascii")


def _esc(value) -> str:
    return html.escape("" if value is None else str(value))


def render_html(photos: list[dict]) -> str:
    cards = []
    for p in photos:
        camera = ", ".join(x for x in [p.get("camera_make"), p.get("camera_model")] if x) or "-"
        gps = (
            f"{p['gps_latitude']}, {p['gps_longitude']}"
            if p.get("gps_latitude") is not None and p.get("gps_longitude") is not None
            else "-"
        )
        persons = "; ".join(
            f"{per['name']} ({per['area_x']:.2f},{per['area_y']:.2f} {per['area_w']:.2f}x{per['area_h']:.2f})"
            for per in p.get("persons", [])
        )
        cards.append(CARD.format(
            img=_thumb_data_uri(p.get("thumbnail")),
            name=_esc(p.get("file_name")),
            taken_at=_esc(p.get("taken_at")),
            camera=_esc(camera),
            iso=_esc(p.get("iso") or "-"),
            aperture=_esc(p.get("aperture") or "-"),
            shutter=_esc(p.get("shutter_speed") or "-"),
            focal=_esc(p.get("focal_length") or "-"),
            gps=_esc(gps),
            location=_esc(", ".join(x for x in [p.get("location"), p.get("country")] if x) or "-"),
            description=_esc(p.get("description")),
            persons=_esc(persons),
            subjects=_esc(", ".join(p.get("subjects", []))),
        ))
    return PAGE.format(count=len(photos), cards="\n".join(cards))


def export_photos_html(output_path: str, max_photos: Optional[int]) -> int:
    photos = fetch_photos(max_photos)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(render_html(photos))
    return len(photos)
