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
  - [ ] Duplicate files detected by SHA-256 hash are re-inserted
  - [ ] Progress is shown during scanning
  - [ ] Scanned directory is on nfs share
  - [ ] Files on nfs are not te be written or edited
- **Notes:** Implemented in `src/fotodb/scanner/scanner.py` and `cli.py scan`.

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
- **Description:** Create a JPEG thumbnail (max 640px) for every scanned photo and store its path in the database.
- **Acceptance criteria:**
  - [ ] Thumbnail fits within 640x640 preserving aspect ratio
  - [ ] Thumbnail path stored in a database blob field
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
- **Description:** All photo records persist in a MariaDB database; re-scanning the same file updates the record instead of duplicating it.
- **Acceptance criteria:**
  - [ ] MariaDB with schema auto-applied is on a dedicated mariadb-server
  - [ ] Upsert on `file_path` unique key
- **Notes:** Schema in `src/fotodb/db/schema.sql`, connection in `connection.py`.
