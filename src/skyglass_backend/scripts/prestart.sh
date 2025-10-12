#! /usr/bin/env bash

set -e
set -x

# Let the DB start
python skyglass_backend/backend_pre_start.py

# Run migrations
alembic upgrade head

# Create initial data in DB
python skyglass_backend/initial_data.py
