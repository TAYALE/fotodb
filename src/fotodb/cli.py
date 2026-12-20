import logging
import os
import sys
import time
from pathlib import Path

import click
from dotenv import load_dotenv

from .db.connection import get_connection
from .db.models import Photo, Subject, is_photo_complete, should_stop_processing
from .description.generator import generate_description, should_skip_description
from .export.html import export_photos_html
from .metadata.extractor import extract_metadata
from .metadata.geocoder import reverse_geocode
from .scanner.scanner import compute_file_hash, scan_photos
from .thumbnail.generator import generate_thumbnail

load_dotenv()


def ascii_bar(done: int, total: int, width: int = 30) -> str:
    """Plain-text progress bar that renders in any terminal."""
    if total <= 0:
        return "[" + "-" * width + "]"
    frac = min(done / total, 1.0)
    filled = int(width * frac)
    return "[" + "#" * filled + "-" * (width - filled) + "]"


@click.group()
def cli():
    """fotodb - Scan photos and store metadata in MariaDB."""


@cli.command()
@click.argument("source_dir", required=False)
@click.option("--with-descriptions", is_flag=True, help="Generate AI descriptions")
@click.option("--with-thumbnails", is_flag=True, default=True, help="Generate thumbnails")
@click.option("--limit", "-n", type=int, default=10, show_default=True,
              help="Max number of photos to process this run")
@click.option("--all", "-a", "scan_all", is_flag=True,
              help="Full scan: process all photos (no limit)")
@click.option("--reset", is_flag=True,
              help="Delete all records from photos/photo_persons/photo_subjects before scanning")
@click.option("--quick", is_flag=True,
              help="Quickscan: store only file_name, file_path and file_hash")
@click.option("--log", "-l", "log_file", type=click.Path(dir_okay=False),
              help="Write all steps and errors with timestamps to this log file")
def scan(source_dir: str, with_descriptions: bool, with_thumbnails: bool,
         limit: int, scan_all: bool, reset: bool, quick: bool, log_file: str):
    """Scan a directory of photos and store metadata in the database.

    Restartable: photos already complete in the database are skipped.
    Processes at most --limit photos per run (default 10); use -a for all.
    """
    logger = None
    if log_file:
        logger = logging.getLogger("fotodb.scan")
        logger.setLevel(logging.DEBUG)
        logger.propagate = False
        logger.handlers.clear()
        fh = logging.FileHandler(log_file, mode="a", encoding="utf-8")
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(fh)

    def out(msg: str, err: bool = False):
        click.echo(msg, err=err)
        if logger:
            (logger.error if err else logger.info)(msg)

    def dbg(msg: str):
        if logger:
            logger.debug(msg)

    if reset:
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM photos")
            n_photos = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM photo_persons")
            n_persons = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM photo_subjects")
            n_subjects = cursor.fetchone()[0]
            cursor.close()
        if not click.confirm(
            f"Delete ALL records ({n_photos} photos, {n_persons} person tags, "
            f"{n_subjects} subject tags)? This cannot be undone."
        ):
            out("Aborted. Nothing was deleted.")
            return
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM photo_subjects")
            cursor.execute("DELETE FROM photo_persons")
            cursor.execute("DELETE FROM photos")
            conn.commit()
            cursor.close()
        out(f"Reset: deleted {n_photos} photos and all person/subject tags.")
        return

    if not source_dir:
        raise click.UsageError("SOURCE_DIR is required unless --reset is used.")
    if not os.path.isdir(source_dir):
        raise click.UsageError(f"Not a directory: {source_dir}")

    max_photos = None if scan_all else limit
    count = 0
    skipped = 0
    failed = 0

    files = list(scan_photos(source_dir))
    total = len(files)
    out(f"Found {total} photos in {source_dir}")
    run_start = time.perf_counter()
    i = 0
    try:
        for i, file_path in enumerate(files, 1):
            bar = ascii_bar(i - 1, total)
            if should_stop_processing(count, max_photos):
                out(f"{bar} Reached limit of {limit} processed photos this run "
                           f"({skipped} skipped). Use -a / --all for a full scan.")
                break
            name = os.path.basename(file_path)
            resolved = str(Path(file_path).resolve())

            with get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT id, thumbnail, description, gps_latitude, gps_longitude, country, location "
                    "FROM photos WHERE file_path = %s",
                    (resolved,),
                )
                row = cursor.fetchone()
                existing_id = row[0] if row else None
                existing_description = row[2] if row else None
                desc_required = with_descriptions and not quick and not should_skip_description(file_path)
                if is_photo_complete(row, with_thumbnails and not quick, desc_required):
                    skipped += 1
                    out(f"{bar} [{i:>5}/{total}] skip {name} (photo_id={existing_id}, already complete, done={count} skipped={skipped})")
                    dbg(f"cli.scan: skip photo_id={existing_id} file={file_path} (already complete)")
                    cursor.close()
                    continue

                steps = ["hash"] if quick else ["hash", "EXIF"]
                if with_thumbnails and not quick:
                    steps.append("thumbnail")
                if with_descriptions and not quick:
                    steps.append("description")
                out(f"{bar} [{i:>5}/{total}] processing {name} (photo_id={existing_id}) ({', '.join(steps)})")
                dbg(f"cli.scan: processing photo_id={existing_id} file={file_path} steps={steps}")

                ok = False
                file_start = time.perf_counter()
                try:
                    dbg(f"cli.scan: compute_file_hash(file_path={file_path})")
                    file_hash = compute_file_hash(file_path)
                    if quick:
                        photo = Photo(file_path=resolved, file_name=name, file_hash=file_hash)
                    else:
                        dbg(f"cli.scan: extract_metadata(file_path={file_path}, file_hash={file_hash[:12]}...)")
                        photo = extract_metadata(file_path, file_hash)
                        if photo.gps_latitude is not None and photo.gps_longitude is not None:
                            try:
                                dbg(f"cli.scan: reverse_geocode(lat={photo.gps_latitude}, lon={photo.gps_longitude})")
                                iso, loc, country_nl = reverse_geocode(photo.gps_latitude, photo.gps_longitude)
                                photo.country = photo.country or iso
                                photo.location = photo.location or loc
                                if iso and country_nl:
                                    cursor.execute(
                                        "INSERT INTO countries (iso_code, name_nl) VALUES (%s, %s) "
                                        "ON DUPLICATE KEY UPDATE name_nl = VALUES(name_nl)",
                                        (iso, country_nl),
                                    )
                            except Exception as e:
                                dbg(f"cli.scan: reverse_geocode failed: {type(e).__name__}: {e}")

                    if with_thumbnails and not quick:
                        dbg(f"cli.scan: generate_thumbnail(file_path={file_path})")
                        photo.thumbnail = generate_thumbnail(file_path)

                    if with_descriptions and not quick:
                        if should_skip_description(file_path):
                            dbg(f"cli.scan: description skipped (RAW or >20MB) for {name}")
                            out(f"        note: description skipped for {name} (RAW or >20MB, not sent to API)")
                        else:
                            try:
                                if existing_description:
                                    dbg(f"cli.scan: reusing existing description for photo_id={existing_id}")
                                    photo.description = existing_description
                                    cursor.execute(
                                        "SELECT subject FROM photo_subjects WHERE photo_id = %s", (existing_id,))
                                    photo.subjects = [Subject(name=r[0]) for r in cursor.fetchall()]
                                else:
                                    dbg(f"cli.scan: generate_description(file_path={file_path}, size={os.path.getsize(file_path)} bytes)")
                                    photo.description, subjects = generate_description(file_path)
                                    photo.subjects = [Subject(name=s) for s in subjects]
                                    dbg(f"cli.scan: generate_description returned description_len={len(photo.description or '')} subjects={subjects}")
                            except Exception as e:
                                out(f"        warning: description failed for {name}: {e}", err=True)
                                dbg(f"cli.scan: generate_description raised {type(e).__name__}: {e}")

                    dbg(f"cli.scan: photo.to_insert_sql() + DB insert for {name}")
                    sql, params = photo.to_insert_sql()
                    cursor.execute(sql, params)
                    cursor.execute("SELECT id FROM photos WHERE file_path = %s", (photo.file_path,))
                    photo_id = cursor.fetchone()[0]
                    dbg(f"cli.scan: photo_id={photo_id}, persons={len(photo.persons)}, subjects={len(photo.subjects)}")
                    cursor.execute("DELETE FROM photo_persons WHERE photo_id = %s", (photo_id,))
                    for person in photo.persons:
                        person_sql, person_params = person.to_insert_sql(photo_id)
                        cursor.execute(person_sql, person_params)
                    cursor.execute("DELETE FROM photo_subjects WHERE photo_id = %s", (photo_id,))
                    for subject in photo.subjects:
                        subject_sql, subject_params = subject.to_insert_sql(photo_id)
                        cursor.execute(subject_sql, subject_params)
                    conn.commit()
                    ok = True
                except Exception as e:
                    conn.rollback()
                    failed += 1
                    out(f"{bar} [{i:>5}/{total}] FAILED {name}: {e} (done={count} skipped={skipped} failed={failed})", err=True)
                    dbg(f"cli.scan: FAILED {name}: {type(e).__name__}: {e}")
                finally:
                    cursor.close()

            if ok:
                count += 1
                elapsed = time.perf_counter() - file_start
                out(f"{bar} [{i:>5}/{total}] done {name} in {elapsed:.1f}s (done={count} skipped={skipped})")
                dbg(f"cli.scan: done photo_id={existing_id} file={file_path} elapsed={elapsed:.2f}s")
    except KeyboardInterrupt:
        out(f"\nInterrupted at [{i}/{total}]. Re-run the same command to resume "
                   f"(done={count} skipped={skipped} failed={failed}).")
        return

    total_elapsed = time.perf_counter() - run_start
    avg = total_elapsed / count if count else 0.0
    out(f"Done. Processed {count} of {total} photos in {total_elapsed:.1f}s "
               f"(avg {avg:.1f}s/photo), skipped {skipped} already complete, {failed} failed.")


@cli.command()
@click.argument("output", type=click.Path(dir_okay=False))
@click.option("--limit", "-n", type=int, default=500, show_default=True,
              help="Max number of photos in the HTML export")
@click.option("--all", "-a", "export_all", is_flag=True,
              help="Include all photos (no limit)")
def export(output: str, limit: int, export_all: bool):
    """Export photos and people tags to a static, self-contained HTML file."""
    max_photos = None if export_all else limit
    count = export_photos_html(output, max_photos)
    click.echo(f"Wrote {count} photos to {output}")


@cli.command()
@click.argument("photo_id", type=int)
def show(photo_id: int):
    """Show details for a photo by ID (including people and subjects)."""
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, file_path, file_name, file_size, file_hash, mime_type, width, height, "
            "taken_at, camera_make, camera_model, lens_model, iso, aperture, shutter_speed, "
            "focal_length, gps_latitude, gps_longitude, country, location, description, created_at, updated_at "
            "FROM photos WHERE id = %s",
            (photo_id,),
        )
        row = cursor.fetchone()
        cursor.execute(
            "SELECT name, area_x, area_y, area_w, area_h FROM photo_persons WHERE photo_id = %s",
            (photo_id,),
        )
        persons = cursor.fetchall()
        cursor.execute(
            "SELECT subject FROM photo_subjects WHERE photo_id = %s ORDER BY subject",
            (photo_id,),
        )
        subjects = [r["subject"] for r in cursor.fetchall()]
        cursor.close()
    if row:
        for key, value in row.items():
            click.echo(f"{key}: {value}")
        click.echo(f"persons: {', '.join(p['name'] for p in persons) or '-'}")
        click.echo(f"subjects: {', '.join(subjects) or '-'}")
    else:
        click.echo(f"No photo with ID {photo_id}")


@cli.command()
@click.argument("query")
def search(query: str):
    """Search photos by description, camera model, file name, person name, or subject."""
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT DISTINCT p.id, p.file_name, p.taken_at, p.camera_model, p.description, "
            "p.country, p.location, c.name_nl AS country_name "
            "FROM photos p "
            "LEFT JOIN photo_persons pp ON pp.photo_id = p.id "
            "LEFT JOIN photo_subjects ps ON ps.photo_id = p.id "
            "LEFT JOIN countries c ON c.iso_code = p.country "
            "WHERE p.description LIKE %s OR p.camera_model LIKE %s OR p.file_name LIKE %s "
            "OR pp.name LIKE %s OR ps.subject LIKE %s OR p.location LIKE %s "
            "OR p.country LIKE %s OR c.name_nl LIKE %s",
            (f"%{query}%",) * 8,
        )
        rows = cursor.fetchall()
        cursor.close()
    for row in rows:
        click.echo(f"[{row['id']}] {row['file_name']} | {row['taken_at']} | {row['camera_model']}")
        if row["description"]:
            click.echo(f"    {row['description'][:120]}")
    click.echo(f"{len(rows)} result(s)")


if __name__ == "__main__":
    cli()
