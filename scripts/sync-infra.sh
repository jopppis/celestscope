#!/bin/bash
set -eo pipefail

if [ -z "$1" ]; then
    echo "Usage: $0 <server> [restart_container]"
    echo "Example: $0 user@your-server.example.com"
    echo "         $0 user@your-server.example.com grafana"
    echo ""
    echo "Container options:"
    echo "  (none)        Sync only, no restart (default)"
    echo "  all           Restart all monitoring services"
    echo "  grafana       Restart only Grafana"
    echo "  prometheus    Restart only Prometheus"
    echo "  node-exporter Restart only Node Exporter"
    echo "  traefik       Restart only Traefik (in traefik-public)"
    echo "  backup        Restart only Backup (in backup)"
    exit 1
fi

SERVER="$1"
RESTART_CONTAINER="${2:-none}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo "Syncing traefik config..."
rsync -a "$PROJECT_ROOT/docker-compose.traefik.yml" "$SERVER:/home/celestscope/traefik-public/docker-compose.yml"

echo "Syncing monitoring stack..."
rsync -a --exclude '.env' "$PROJECT_ROOT/monitoring/" "$SERVER:/home/celestscope/monitoring/"

echo "Syncing backup stack..."
rsync -a --exclude '.env' "$PROJECT_ROOT/backup/" "$SERVER:/home/celestscope/backup/"

if [ "$RESTART_CONTAINER" = "none" ]; then
    echo "Infra configuration synchronized."
elif [ "$RESTART_CONTAINER" = "all" ]; then
    echo "Restarting all monitoring services..."
    ssh "$SERVER" "cd /home/celestscope/monitoring && docker compose down && docker compose up -d"
    echo "Restarting Traefik..."
    ssh "$SERVER" "cd /home/celestscope/traefik-public && docker compose up -d --force-recreate"
    echo "Restarting Backup..."
    ssh "$SERVER" "cd /home/celestscope/backup && docker compose up -d --force-recreate"
    echo "Infra configuration synchronized."
elif [ "$RESTART_CONTAINER" = "traefik" ]; then
    echo "Restarting Traefik..."
    ssh "$SERVER" "cd /home/celestscope/traefik-public && docker compose up -d --force-recreate"
    echo "Infra configuration synchronized."
elif [ "$RESTART_CONTAINER" = "backup" ]; then
    echo "Restarting Backup..."
    ssh "$SERVER" "cd /home/celestscope/backup && docker compose up -d --force-recreate"
    echo "Infra configuration synchronized."
else
    echo "Restarting $RESTART_CONTAINER..."
    ssh "$SERVER" "cd /home/celestscope/monitoring && docker compose up -d --force-recreate $RESTART_CONTAINER"
    echo "Infra configuration synchronized."
fi
