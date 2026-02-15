#!/bin/bash
set -eo pipefail

# Cleanup prometheus multiprocess directory if it exists
# This is needed e.g. for docker compose restart commands
if [ -n "$PROMETHEUS_MULTIPROC_DIR" ]; then
    echo "Cleaning up Prometheus multiprocess directory: $PROMETHEUS_MULTIPROC_DIR"
    rm -rf "$PROMETHEUS_MULTIPROC_DIR"/*
fi

# Exec the passed command
exec "$@"
