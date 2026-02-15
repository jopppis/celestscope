#!/bin/bash

# Export only the variables needed by the backup script so cron can source them.
# (Avoids leaking unrelated secrets into the file.)
{
    echo "POSTGRES_HOST=$POSTGRES_HOST"
    echo "POSTGRES_USER=$POSTGRES_USER"
    echo "POSTGRES_PASSWORD=$POSTGRES_PASSWORD"
    echo "POSTGRES_DB=$POSTGRES_DB"
    echo "RESTIC_PASSWORD=$RESTIC_PASSWORD"
    echo "STORAGE_S3_ACCESS_KEY=$STORAGE_S3_ACCESS_KEY"
    echo "STORAGE_S3_SECRET_KEY=$STORAGE_S3_SECRET_KEY"
    echo "STORAGE_S3_ENDPOINT=$STORAGE_S3_ENDPOINT"
    echo "STORAGE_S3_BACKUP_BUCKET=$STORAGE_S3_BACKUP_BUCKET"
} > /app/env.sh
chmod 600 /app/env.sh

echo "Environment variables saved to /app/env.sh"

# Execute the passed command (crond)
exec "$@"
