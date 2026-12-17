import os
import os
import sys
from pathlib import Path

import click
from dotenv import load_dotenv

from .db.connection import get_connection
from .db.models import is_photo_complete, should_stop_processing
from .description.generator import generate_description
from .export.html import export_photos_html
from .metadata.extractor import extract_metadata
from .scanner.scanner import compute_file_hash, scan_photos
from .thumbnail.generator import generate_thumbnail

load_dotenv()


@click.group()
def cli():
    """fotodb - Scan photos and store metadata in MariaDB."""


@cli.command()
@click.argument("source_dir", type=click.Path(exists=True, file_okay=False))
@click.option("--with-descriptions", is_flag=True, help="Generate AI descriptions")
@click.option("--with-thumbnails", is_flag=True, default=True, help="Generate thumbnails")
@click.option("--limit", "-n", type=int, default=10, show_default=True,
              help="Max number of photos to process this run")
@click.option("--all", "-a", "scan_all", is_flag=True,
              help="Full scan: process all photos (no limit)")
def scan(source_dir: str, with_descriptions: bool, with_thumbnails: bool,
         limit: int, scan_all: bool):
    """Scan a directory of photos and store metadata in the database.

    Restartable: photos already complete in the database are skipped.
    Processes at most --limit photos per run (default 10); use -a for all.
    """
    max_photos = None if scan_all else limit
    count = 0
    skipped = 0
    failed = 0
    files = list(scan_photos(source_dir))
    total = len(files)
    click.echo(f"Found {total} photos in {source_dir}")
    i = 0
    try:
        for i, file_path in enumerate(files, 1):
            if should_stop_processing(count, max_photos):
                click.echo(f"Reached limit of {limit} processed photos this run "
                           f"({skipped} skipped). Use -a / --all for a full scan.")
                break
            name = os.path.basename(file_path)
            resolved = str(Path(file_path).resolve())

            with get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT thumbnail, description FROM photos WHERE file_path = %s",
                    (resolved,),
                )
                row = cursor.fetchone()
                if is_photo_complete(row, with_thumbnails, with_descriptions):
                    skipped += 1
                    click.echo(f"[{i:>5}/{total}] skip {name} (already complete, done={count} skipped={skipped})")
                    cursor.close()
                    continue

                steps = ["hash", "EXIF"]
                if with_thumbnails:
                    steps.append("thumbnail")
                if with_descriptions:
                    steps.append("description")
                click.echo(f"[{i:>5}/{total}] processing {name} ({', '.join(steps)})")

                ok = False
                try:
                    file_hash = compute_file_hash(file_path)
                    photo = extract_metadata(file_path, file_hash)

                    if with_thumbnails:
                        photo.thumbnail = generate_thumbnail(file_path)

                    if with_descriptions:
                        try:
                            photo.description = generate_description(file_path)
                        except Exception as e:
                            click.echo(f"        warning: description failed for {name}: {e}", err=True)

                    sql, params = photo.to_insert_sql()
                    cursor.execute(sql, params)
                    cursor.execute("SELECT id FROM photos WHERE file_path = %s", (photo.file_path,))
                    photo_id = cursor.fetchone()[0]
                    cursor.execute("DELETE FROM photo_persons WHERE photo_id = %s", (photo_id,))
                    for person in photo.persons:
                        person_sql, person_params = person.to_insert_sql(photo_id)
                        cursor.execute(person_sql, person_params)
                    conn.commit()
                    ok = True
                except Exception as e:
                    conn.rollback()
                    failed += 1
                    click.echo(f"[{i:>5}/{total}] FAILED {name}: {e} (done={count} skipped={skipped} failed={failed})", err=True)
                finally:
                    cursor.close()

            if ok:
                count += 1
                click.echo(f"[{i:>5}/{total}] done {name} (done={count} skipped={skipped})")
    except KeyboardInterrupt:
        click.echo(f"\nInterrupted at [{i}/{total}]. Re-run the same command to resume "
                   f"(done={count} skipped={skipped} failed={failed}).")
        return

    click.echo(f"Done. Processed {count} of {total} photos, skipped {skipped} already complete, {failed} failed.")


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
    """Show details for a photo by ID."""
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM photos WHERE id = %s", (photo_id,))
        row = cursor.fetchone()
        cursor.close()
    if row:
        for key, value in row.items():
            click.echo(f"{key}: {value}")
    else:
        click.echo(f"No photo with ID {photo_id}")


@cli.command()
@click.argument("query")
def search(query: str):
    """Search photos by description, camera model, file name, or person name."""
    with get_connection() as conn:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT DISTINCT p.id, p.file_name, p.taken_at, p.camera_model, p.description "
            "FROM photos p LEFT JOIN photo_persons pp ON pp.photo_id = p.id "
            "WHERE p.description LIKE %s OR p.camera_model LIKE %s OR p.file_name LIKE %s "
            "OR pp.name LIKE %s",
            (f"%{query}%", f"%{query}%", f"%{query}%", f"%{query}%"),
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
