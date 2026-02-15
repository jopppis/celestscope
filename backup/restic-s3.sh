#!/bin/bash
set -eo pipefail

# Load environment variables saved by entrypoint
if [ -f /app/env.sh ]; then
    set -a
    source /app/env.sh
    set +a
fi

# Set up S3 restic repository
export AWS_ACCESS_KEY_ID="$STORAGE_S3_ACCESS_KEY"
export AWS_SECRET_ACCESS_KEY="$STORAGE_S3_SECRET_KEY"
export RESTIC_REPOSITORY="s3:${STORAGE_S3_ENDPOINT}/${STORAGE_S3_BACKUP_BUCKET}"

# Pass through to restic
exec restic "$@"
