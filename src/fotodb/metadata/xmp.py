import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Optional

XMP_NS = b"http://ns.adobe.com/xap/1.0/\x00"


@dataclass
class PersonTag:
    name: str
    area_x: float
    area_y: float
    area_w: float
    area_h: float


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def read_xmp_packet(file_path: str, max_bytes: int = 1024 * 1024) -> Optional[bytes]:
    with open(file_path, "rb") as f:
        data = f.read(max_bytes)
    idx = data.find(XMP_NS)
    if idx == -1:
        return None
    start = data.find(b"<?xpacket", 0, idx)
    if start == -1:
        start = idx + len(XMP_NS)
    end = data.find(b"</x:xmpmeta>", start)
    if end == -1:
        return None
    return data[start:end + len(b"</x:xmpmeta>")]


def parse_people_tags(xmp: bytes) -> list[PersonTag]:
    root = ET.fromstring(xmp)
    people = []
    for li in root.iter():
        if _local(li.tag) != "li":
            continue
        name_el = None
        area_el = None
        for child in li.iter():
            ln = _local(child.tag)
            if ln == "Name" and name_el is None:
                name_el = child
            elif ln == "Area" and area_el is None:
                area_el = child
        if name_el is None or area_el is None:
            continue
        name = (name_el.text or "").strip()
        if not name:
            continue
        coords = {}
        for c in area_el.iter():
            ln = _local(c.tag)
            if ln in ("x", "y", "w", "h") and c.text:
                try:
                    coords[ln] = float(c.text)
                except ValueError:
                    pass
        for k in ("x", "y", "w", "h"):
            if k not in coords and k in area_el.attrib:
                try:
                    coords[k] = float(area_el.attrib[k])
                except ValueError:
                    pass
        people.append(PersonTag(
            name=name,
            area_x=coords.get("x", 0.0),
            area_y=coords.get("y", 0.0),
            area_w=coords.get("w", 0.0),
            area_h=coords.get("h", 0.0),
        ))
    return people
