#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCHEMA_FILE="$SCRIPT_DIR/../src/fotodb/db/schema.sql"

if ! command -v mysql &>/dev/null; then
    echo "mysql client not found. Install it or point DB_HOST to your dedicated MariaDB server." >&2
    exit 1
fi

DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-3306}"
DB_USER="${DB_USER:-root}"
DB_PASSWORD="${DB_PASSWORD:-rootpassword}"

echo "Initializing database on ${DB_HOST}:${DB_PORT}..."
mysql -h "$DB_HOST" -P "$DB_PORT" -u "$DB_USER" -p"$DB_PASSWORD" < "$SCHEMA_FILE"
echo "Database initialized."
