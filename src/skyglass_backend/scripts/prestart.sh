#! /usr/bin/env bash

set -e
set -x

# Let the DB start
skyglass-backend-pre-start

# Run migrations
alembic upgrade head

# Create initial data in DB
skyglass-initial-data
