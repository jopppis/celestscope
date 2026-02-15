FROM alpine:3.23

# Install dependencies
RUN apk add --no-cache \
    postgresql18-client \
    restic \
    bash \
    curl \
    ca-certificates

# Create backup user and directory
WORKDIR /app

# Copy backup and restore scripts
COPY backup.sh /usr/local/bin/backup.sh
COPY restore.sh /usr/local/bin/restore.sh
COPY restic-s3.sh /usr/local/bin/restic-s3.sh
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/backup.sh /usr/local/bin/restore.sh /usr/local/bin/restic-s3.sh /usr/local/bin/entrypoint.sh

# Setup Cron
# Run backup at 03:23 every day, output to container stdout
RUN echo "23 3 * * * /usr/local/bin/backup.sh >> /proc/1/fd/1 2>&1" > /etc/crontabs/root

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]

# Start cron in foreground
CMD ["crond", "-f", "-d", "8"]
