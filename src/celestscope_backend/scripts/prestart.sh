#! /usr/bin/env bash

set -eo pipefail
set -x

# Let the DB start
celestscope-backend-pre-start

# Run migrations
alembic upgrade head

# Create initial data in DB
celestscope-initial-data
