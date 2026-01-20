#!/bin/bash
set -e

if [ -z "$1" ]; then
    echo "Usage: $0 <server>"
    echo "Example: $0 user@your-server.example.com"
    exit 1
fi

SERVER="$1"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "Syncing traefik config..."
rsync -a "$PROJECT_ROOT/docker-compose.traefik.yml" "$SERVER:/home/skyglass/traefik-public/docker-compose.yml"

echo "Syncing monitoring stack..."
rsync -a "$PROJECT_ROOT/monitoring/" "$SERVER:/home/skyglass/monitoring/"

echo "Restarting monitoring services..."
ssh "$SERVER" "cd /home/skyglass/monitoring && docker compose down && docker compose up -d"

echo "Done. Remember to restart Traefik on the server if needed:"
echo "  cd /home/skyglass/traefik-public && docker compose up -d"
