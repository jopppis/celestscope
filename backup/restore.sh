#!/bin/bash
set -eo pipefail

# Load environment variables saved by entrypoint
if [ -f /app/env.sh ]; then
    set -a
    source /app/env.sh
    set +a
fi

USE_S3=false
SNAPSHOT_ID=""

for arg in "$@"; do
    case "$arg" in
        --s3) USE_S3=true ;;
        *) SNAPSHOT_ID="$arg" ;;
    esac
done

if [ -z "$SNAPSHOT_ID" ]; then
    echo "Usage: restore.sh [--s3] <snapshot-id>"
    echo ""
    echo "  --s3    Restore from the remote S3 repository instead of local"
    echo ""
    echo "List available snapshots with: restic snapshots"
    exit 1
fi

if [ "$USE_S3" = true ]; then
    echo "Using remote S3 repository..."
    export AWS_ACCESS_KEY_ID="$STORAGE_S3_ACCESS_KEY"
    export AWS_SECRET_ACCESS_KEY="$STORAGE_S3_SECRET_KEY"
    export RESTIC_REPOSITORY="s3:${STORAGE_S3_ENDPOINT}/${STORAGE_S3_BACKUP_BUCKET}"
fi

RESTORE_FILE="/tmp/restore_dump.sql"

echo "Restoring snapshot $SNAPSHOT_ID from $RESTIC_REPOSITORY..."

# Extract dump from restic
echo "Extracting dump from restic..."
restic dump "$SNAPSHOT_ID" /backup/db_dump.sql > "$RESTORE_FILE"
echo "Dump extracted to $RESTORE_FILE"

# Restore to database
echo "Restoring to database $POSTGRES_DB..."
export PGPASSWORD="$POSTGRES_PASSWORD"
pg_restore -h "$POSTGRES_HOST" -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists "$RESTORE_FILE"

# Cleanup
rm -f "$RESTORE_FILE"

echo "Restore completed successfully."
