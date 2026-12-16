# fotodb

Scan photo files and store metadata in a MariaDB database, including thumbnails and AI-generated descriptions.

## Features

- Recursively scans a directory for photo files (JPEG, PNG, TIFF, RAW, etc.)
- Extracts EXIF metadata: camera make/model, lens, ISO, aperture, shutter speed, focal length, GPS, timestamp
- Generates thumbnail images (640px JPEG) stored as BLOB in the database
- Extracts Google Photos people tags (name + face coordinates) for person-based search
- Restartable scanning: skips photos already complete in the database, with per-file progress
- Generates AI descriptions using Mistral's Pixtral vision model
- Stores everything in MariaDB with upsert support (no duplicates)
- CLI for scanning, searching, and viewing photo records

## Project Structure

```
fotodb/
├── pyproject.toml              # Package config + dependencies
├── requirements.txt
├── .env.example                # Environment template
├── scripts/
│   └── init_db.sh              # Manual DB init script
├── src/fotodb/
│   ├── cli.py                  # CLI entry point (scan, show, search)
│   ├── config.py               # Centralized configuration
│   ├── db/
│   │   ├── schema.sql          # photos table definition
│   │   ├── connection.py       # MariaDB connection pool
│   │   └── models.py           # Photo dataclass + SQL
│   ├── scanner/
│   │   └── scanner.py          # Directory scanner + file hashing
│   ├── metadata/
│   │   └── extractor.py        # EXIF metadata extraction
│   ├── thumbnail/
│   │   └── generator.py        # Thumbnail generation (Pillow)
│   └── description/
│       └── generator.py        # AI description (Mistral Pixtral)
└── tests/
    └── test_models.py
```

## Setup

1. Copy `.env.example` to `.env` and fill in values:
   ```bash
   cp .env.example .env
   ```

2. Ensure MariaDB is running on your dedicated server and the schema is applied:
   ```bash
   ./scripts/init_db.sh
   ```

3. Install the package:
   ```bash
   pip install -e .
   ```

## Usage

Scan a directory of photos (default: max 10 photos per run; `-a` for full scan):
```bash
fotodb scan /path/to/photos --with-descriptions          # up to 10 photos
fotodb scan /path/to/photos -n 100 --with-descriptions     # up to 100 photos
fotodb scan /path/to/photos -a --with-descriptions        # all photos
```

Show a photo by ID:
```bash
fotodb show 1
```

Search photos:
```bash
fotodb search "sunset"
```

Export to a static HTML file (default max 500 photos, `-a` for all):
```bash
fotodb export report.html
fotodb export report.html -n 50
fotodb export report.html -a
```

## Database Schema

The `photos` table stores file info, EXIF metadata, generated description, and thumbnail path. See `src/fotodb/db/schema.sql`.
