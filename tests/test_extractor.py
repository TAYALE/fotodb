import piexif
from PIL import Image

from src.fotodb.metadata.extractor import extract_metadata


def _make_jpeg_with_exif(path):
    img = Image.new("RGB", (64, 48), (120, 60, 30))
    exif_dict = {
        "0th": {
            piexif.ImageIFD.Make: b"Canon",
            piexif.ImageIFD.Model: b"Canon EOS 60D",
        },
        "Exif": {
            piexif.ExifIFD.DateTimeOriginal: b"2015:12:20 16:11:17",
            piexif.ExifIFD.ISOSpeedRatings: 800,
            piexif.ExifIFD.FNumber: (40, 10),
            piexif.ExifIFD.ExposureTime: (1, 8),
            piexif.ExifIFD.FocalLength: (17, 1),
        },
        "GPS": {
            piexif.GPSIFD.GPSLatitudeRef: b"N",
            piexif.GPSIFD.GPSLatitude: ((52, 1), (0, 1), (0, 1)),
        },
    }
    img.save(path, exif=piexif.dump(exif_dict))


def test_extract_metadata_reads_exif(tmp_path):
    path = str(tmp_path / "test.jpg")
    _make_jpeg_with_exif(path)
    photo = extract_metadata(path, "abc123")
    assert photo.camera_make == "Canon"
    assert photo.camera_model == "Canon EOS 60D"
    assert photo.taken_at is not None and photo.taken_at.year == 2015
    assert photo.iso == 800
    assert photo.aperture == 4.0
    assert photo.shutter_speed == "1/8"
    assert photo.focal_length == 17.0
    assert photo.gps_latitude == 52.0
    assert photo.width == 64 and photo.height == 48
    assert photo.mime_type == "image/jpeg"
