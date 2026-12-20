# Functional Requirements

## How to use this file

Each functional demand is a section below. Fill in the fields as the demand is refined. Link to a GitHub issue when one is opened (e.g. `Issue: #3`).

Template:

```markdown
### FR-XXX: Short title
- **Status:** proposed | approved | in progress | done
- **Priority:** must | should | could | won't
- **Issue:** #N (optional)
- **Description:** What the system must do.
- **Acceptance criteria:**
  - [ ] Criterion 1
  - [ ] Criterion 2
- **Notes:** Dependencies, constraints, open questions.
```

---

### FR-001: Scan photo directory
- **Status:** proposed
- **Priority:** must
- **Description:** Recursively scan a given directory for supported photo files and register each one in the database.
- **Acceptance criteria:**
  - [ ] Supports JPEG, PNG, TIFF, BMP, GIF, WebP, HEIC, RAW (CR2/NEF/ARW)
  - [ ] Every file is inserted — no deduplication by hash
  - [ ] Files with identical SHA-256 hash get separate rows; duplicates are found via SQL on `file_hash`:
    `SELECT file_hash, COUNT(*) FROM photos GROUP BY file_hash HAVING COUNT(*) > 1`
  - [ ] Progress is shown during scanning
  - [ ] Scanned directory is on nfs share
  - [ ] Files on nfs are not to be written or edited
- **Notes:** Implemented in `src/fotodb/scanner/scanner.py` and `cli.py scan`. Upsert key is `file_path` only — identical content at a different path is a new row.

### FR-002: Extract EXIF metadata
- **Status:** proposed
- **Priority:** must
- **Description:** Extract camera make/model, lens, ISO, aperture, shutter speed, focal length, GPS coordinates, capture timestamp on timezone and capture timestamp converted to UTC from each photo.
- **Acceptance criteria:**
  - [ ] All listed fields populated when present in the file
  - [ ] Missing EXIF fields stored as NULL, not errors
- **Notes:** Implemented in `src/fotodb/metadata/extractor.py`.

### FR-003: Generate thumbnails
- **Status:** proposed
- **Priority:** must
- **Description:** Create a JPEG thumbnail (max 640px) for every scanned photo and store it in the database.
- **Acceptance criteria:**
  - [ ] Thumbnail fits within 640x640 preserving aspect ratio
  - [ ] Thumbnail bytes stored in the `photos.thumbnail` LONGBLOB field
- **Notes:** Implemented in `src/fotodb/thumbnail/generator.py`.

### FR-004: AI-generated photo description
- **Status:** proposed
- **Priority:** should
- **Description:** Generate a natural-language description of each photo using a vision-language model and store it in `photos.description`.
- **Acceptance criteria:**
  - [ ] Description under 100 words
  - [ ] Description covers subject, setting, lighting, mood
  - [ ] Requires `MISTRAL_API_KEY` in `.env`
- **Notes:** Implemented in `src/fotodb/description/generator.py` (Pixtral).

### FR-005: Search photos
- **Status:** proposed
- **Priority:** should
- **Description:** Allow searching stored photos by file name, camera model, or description text.
- **Acceptance criteria:**
  - [ ] `fotodb search <query>` returns matching photos with key metadata
- **Notes:** Implemented in `cli.py search`.

### FR-006: MariaDB persistence
- **Status:** proposed
- **Priority:** must
- **Description:** All photo records persist in a MariaDB database; re-scanning the same `file_path` updates that row, while identical content at a different path is inserted as a new row (see FR-001).
- **Acceptance criteria:**
  - [ ] MariaDB with schema auto-applied is on a dedicated mariadb-server
  - [ ] Upsert on `file_path` unique key only — `file_hash` is not unique
- **Notes:** Schema in `src/fotodb/db/schema.sql`, connection in `connection.py`.

### FR-007: People tags from Google Photos
- **Status:** done
- **Priority:** should
- **Description:** Extract people tags created by the Google Photos app — person name and face coordinates — from each photo's XMP metadata (`mwg-rs:Regions` / `mwg-rs:Name` / `mwg-rs:Area`) and store them in the database, so photos can be searched by the people on them.
- **Acceptance criteria:**
  - [x] Each detected person stored with name and face area (x, y, width, height) linked to the photo
  - [x] `fotodb search <person name>` returns all photos that person appears in
  - [x] Photos without people tags are stored with no person rows, not an error
- **Notes:** `photo_persons` table (`photo_id`, `name`, `area_x`, `area_y`, `area_w`, `area_h`) in `db/schema.sql`. XMP parsing in `metadata/xmp.py`; extraction wired in `metadata/extractor.py`; person insert + search in `cli.py`.

### FR-008: Restartable scan with per-file progress
- **Status:** done
- **Priority:** must
- **Description:** The scan is restartable: on (re)start it skips photos already complete in the database and only processes records that are missing or incomplete. Progress shows what is being done on which file.
- **Acceptance criteria:**
  - [x] Restarting the scan does not re-process photos whose row exists with all enabled fields (thumbnail, description) populated
  - [x] Rows missing a thumbnail or description (when the corresponding flag is on) are re-processed
  - [x] Each file is echoed as an aligned `[i/total]` line with its steps and running done/skipped counts
- **Notes:** Implemented in `cli.py scan` using `is_photo_complete()` in `db/models.py`; plain per-file progress lines (no terminal control codes).

### FR-009: Limit photos per scan run
- **Status:** done
- **Priority:** should
- **Description:** The scan command accepts an option to cap how many photos are processed in one run. Without the option, at most 10 photos are processed per run. A `-a` / `--all` flag runs a full (unlimited) scan.
- **Acceptance criteria:**
  - [x] `fotodb scan <dir>` processes at most 10 photos (default)
  - [x] `fotodb scan <dir> -n 100` processes at most 100 photos
  - [x] `fotodb scan <dir> -a` processes all photos (no limit)
  - [x] Already-complete (skipped) photos do not count toward the limit; the run stops after the limit of newly processed photos
- **Notes:** Implemented in `cli.py scan` via `--limit/-n` (default 10) and `--all/-a`.

### FR-010: Static HTML export
- **Status:** done
- **Priority:** should
- **Description:** Create a static HTML file containing the data from both tables (`photos` and `photo_persons`), with each thumbnail visible (embedded as base64 data URI from the `thumbnail` BLOB). The export command takes `--limit/-n` (default **500**) and `-a/--all` to include all photos. A filter on the selection will be added later.
- **Acceptance criteria:**
  - [x] `fotodb export report.html` writes at most 500 photos (default)
  - [x] `fotodb export report.html -n 50` writes at most 50 photos
  - [x] `fotodb export report.html -a` includes all photos
  - [x] Each photo in the HTML shows thumbnail image, file name, taken_at, camera, EXIF summary, description, and the people (names + face area) from `photo_persons`
  - [x] The HTML file is self-contained (no external resources) and opens in any browser
- **Notes:** `export` command in `cli.py`; rendering in `export/html.py` (thumbnails embedded via `data:image/jpeg;base64,...`). Filter on the photo selection to be added to `fetch_photos()` later.

### FR-011: Reset option for a clean restart
- **Status:** done
- **Priority:** should
- **Description:** The scan command gets a `--reset` option that deletes all records from both tables (`photos` and `photo_persons`) after a confirmation prompt, then exits — no scan is started and no SOURCE_DIR is required. Handy when file locations change or earlier results are not what was wanted. Deletion respects the foreign keys (`photo_subjects`/`photo_persons` first).
- **Acceptance criteria:**
  - [x] `fotodb scan --reset` (no SOURCE_DIR needed) asks for confirmation, then empties `photos`, `photo_persons` and `photo_subjects` and exits without scanning
  - [x] Declining the confirmation aborts without deleting anything
  - [x] Without `--reset`, existing records are kept and the restart logic (FR-008) applies
  - [x] The reset is confirmed/logged in the output (row counts deleted)

### FR-012: Quickscan option
- **Status:** done
- **Priority:** should
- **Description:** A `--quick` option on scan stores only `file_name`, `file_path` and `file_hash` per photo — no EXIF, thumbnail, description, or people tags. Useful for a fast first pass over a large archive. Quick rows count as incomplete under FR-008, so a later normal scan fills in the missing fields.
- **Acceptance criteria:**
  - [x] `fotodb scan <dir> --quick` inserts only file_name, file_path, file_hash (all other fields NULL)
  - [x] A later `fotodb scan <dir>` (without --quick) re-processes quick rows and fills in the missing fields

### FR-013: Dutch description + subject list (incl. landmarks)
- **Status:** done
- **Priority:** must
- **Description:** The AI description must be in Dutch, and in addition a list of subjects visible in the photo must be stored — e.g. human, dog, cat, bike, car, but also mountains, church, beach. If possible, recognise a landmark and add it as a subject. Subjects are stored per photo so photos can be searched by subject. **RAW files (e.g. .CR2/.NEF/.ARW, typically > 20 MB) must NOT be sent to the vision model** — Mistral rejects files over 20 MB; their `description`/`subjects` stay NULL (EXIF, hash and thumbnail are still stored).
- **Acceptance criteria:**
  - [x] `description` is generated in Dutch
  - [x] Subjects stored in a `photo_subjects` table (`photo_id`, `subject`) with FK cascade, one row per detected subject
  - [x] Landmarks recognised by the vision model are included as subjects (asked in the prompt)
  - [x] `fotodb search <subject>` finds photos by subject (join on `photo_subjects`)
  - [ ] RAW files / files > 20 MB are skipped for description+subjects (logged as such), never sent to the API
- **Notes:** Prompt change in `description/generator.py`; schema addition in `db/schema.sql`; subject insert in `cli.py`; search extended like FR-007.

### FR-014: Logbestand met `-l` optie
- **Status:** done
- **Priority:** should
- **Description:** Scan kan met `-l <bestand>` (bijv. `-l scan.log`) een logbestand wegschrijven waarin alle stappen (processing/done/skip/FAILED per foto, incl. foutmeldingen en timings) worden gelogd, mét timestamps. Bedoeld om te achterhalen waarom een run stopt (bijv. sleep/screen saver van de Mac Mini). Naast de terminal-output dus ook persistent op disk. **Debug-informatie gaat ALLEEN naar het logbestand, nooit naar het scherm:** per stap welke module/functie wordt aangeroepen, welke API-call wordt gedaan (endpoint, model, parameters) en met welke waarden. Secrets (API-keys) mogen NOOIT in de log.
- **Acceptance criteria:**
  - [x] `fotodb scan <dir> -l scan.log` schrijft elke stap + fout met timestamp naar `scan.log`
  - [x] Zonder `-l` verandert niets aan het gedrag
  - [x] Het logbestand bevat de eindregel met totalen (done/skipped/failed + elapsed)
  - [x] Debugregels (DEBUG-niveau) in het logbestand tonen: module + functie per stap, API-call (endpoint/model/params) vóór aanroep, en gebruikte parameters
  - [x] Debug-informatie verschijnt NOOIT op de terminal
  - [x] API-keys of andere secrets staan NOOIT in het logbestand
- **Notes:** Logging via `logging` module in `cli.py` (file handler op DEBUG, console op INFO); interrupted runs loggen een `INTERRUPTED`-regel. In `description/generator.py` logt de API-call model + berichtlengte + image size (nooit de key). Tip voor lange runs: `caffeinate fotodb scan ...` voorkomt slaapstand.

### FR-015: GPS-locatie verrijken (land + plaatsnaam)
- **Status:** done
- **Priority:** should
- **Description:** Als een foto GPS-coördinaten heeft, worden deze bij het scannen omgezet naar een land en een locatie:
  - `photos.country` — ISO 3166-1 alpha-2 code van het land (bv. `NL`, `US`)
  - `photos.location` — dichtstbijzijnde plaatsnaam: dorp, stad, national park, county ofVergelijkbaar (bv. `Yellowstone National Park`, `Chicago`)
  - Nieuwe tabel `countries` (`iso_code` PK, `name_nl`) — wordt automatisch gevuld vanuit de reverse-geocode resultaten (Nominatim met `accept-language=nl`), niet vooraf
  - Reverse geocoding via een gratis service (Nominatim/OpenStreetMap), met rate-limit en caching
  - Velden worden alleen filled als ze leeg zijn (herhaalbare scan)
- **Acceptance criteria:**
  - [x] `photos` heeft kolommen `country` (VARCHAR(2)) en `location` (VARCHAR(255))
  - [x] Tabel `countries` bevat ISO-code + Nederlandse landnaam
  - [x] Scan vult `country`/`location` in bij foto's met GPS als ze leeg zijn
  - [x] Foto's zonder GPS blijven `NULL`
  - [x] `fotodb search <plaats>` matcht ook op `location` en `country`
- **Notes:** Reverse geocoder in nieuw module `metadata/geocoder.py`; schema-uitbreiding in `db/schema.sql`; search in `cli.py` uitbreiden.

### FR-016: Verborgen bestanden overslaan
- **Status:** proposed
- **Priority:** must
- **Description:** Verborgen bestanden (naam begint met `.`, bijv. AppleDouble `._MG_1234.JPG` of `.DS_Store`) zijn nooit echte foto's en moeten worden overgeslagen bij het scannen. Ook verborgen mappen (`.Trash`, `.fseventsd`) worden niet doorzocht.
- **Acceptance criteria:**
  - [ ] `fotodb scan` negeert bestanden én mappen wier naam met `.` begint
  - [ ] `._*` AppleDouble-bestanden worden nooit als foto verwerkt
  - [ ] Zichtbare foto's in gewone mappen worden normaal gescand
- **Notes:** Filter in `scanner.scan_photos` (rglob- lus): `p.name.startswith(".") overslaan en hidden dirs prunen.
