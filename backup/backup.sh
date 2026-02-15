#!/bin/bash
set -eo pipefail

# Load environment variables saved by entrypoint
if [ -f /app/env.sh ]; then
    set -a
    source /app/env.sh
    set +a
fi

# Parse flags
SKIP_S3=false
for arg in "$@"; do
    case "$arg" in
        --skip-s3) SKIP_S3=true ;;
    esac
done

# Configuration
DUMP_DIR="/backup"
DUMP_FILE="$DUMP_DIR/db_dump.sql"

echo "Starting backup process at $(date)..."

# Ensure backup directory exists
mkdir -p "$DUMP_DIR"

# 1. Dump Database
echo "Dumping database..."
export PGPASSWORD="$POSTGRES_PASSWORD"
if pg_dump -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -d "$POSTGRES_DB" -F c -f "$DUMP_FILE"; then
    echo "Database dump successful: $DUMP_FILE"
else
    echo "Database dump failed!"
    exit 1
fi

# --- LOCAL BACKUP ---
echo "--- Starting Local Backup ---"
export RESTIC_REPOSITORY="/backup-repo"
# RESTIC_PASSWORD is assumed to be set

if ! restic snapshots > /dev/null 2>&1; then
    echo "Initializing Local Restic repository..."
    restic init
fi

echo "Backing up to Local Restic..."
restic backup "$DUMP_FILE" --tag "postgres-dump"

echo "Applying Local retention policy..."
restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 12 --keep-yearly 5 --prune

# --- REMOTE BACKUP (S3) ---
if [ "$SKIP_S3" = true ]; then
    echo "--- Skipping S3 Backup (--skip-s3) ---"
elif [ -n "$STORAGE_S3_ACCESS_KEY" ] && [ -n "$STORAGE_S3_SECRET_KEY" ] && [ -n "$STORAGE_S3_ENDPOINT" ] && [ -n "$STORAGE_S3_BACKUP_BUCKET" ]; then
    echo "--- Starting Remote Backup ---"

    export AWS_ACCESS_KEY_ID="$STORAGE_S3_ACCESS_KEY"
    export AWS_SECRET_ACCESS_KEY="$STORAGE_S3_SECRET_KEY"
    export RESTIC_REPOSITORY="s3:${STORAGE_S3_ENDPOINT}/${STORAGE_S3_BACKUP_BUCKET}"

    echo "Remote Repo: $RESTIC_REPOSITORY"

    if ! restic snapshots > /dev/null 2>&1; then
        echo "Initializing Remote Restic repository..."
        restic init
    fi

    echo "Backing up to Remote Restic..."
    restic backup "$DUMP_FILE" --tag "postgres-dump"

    echo "Applying Remote retention policy..."
    restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 12 --keep-yearly 5 --prune

else
    echo "S3 backup configuration missing (STORAGE_S3_... variables). Skipping S3 backup."
fi

# The latest dump file is kept non-persisted storage
# this could be also deleted since it does not provide
# much value
# rm "$DUMP_FILE"

echo "Backup process completed at $(date)."
