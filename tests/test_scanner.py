from src.fotodb.scanner.scanner import scan_photos


def test_scan_photos_skips_hidden_files_and_dirs(tmp_path):
    (tmp_path / "visible.jpg").write_bytes(b"x")
    (tmp_path / "._visible.jpg").write_bytes(b"x")
    (tmp_path / ".DS_Store").write_bytes(b"x")
    hidden_dir = tmp_path / ".Trash"
    hidden_dir.mkdir()
    (hidden_dir / "photo.jpg").write_bytes(b"x")
    found = list(scan_photos(str(tmp_path)))
    assert len(found) == 1
    assert found[0].endswith("visible.jpg")
