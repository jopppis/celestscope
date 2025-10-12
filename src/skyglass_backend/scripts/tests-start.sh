#! /usr/bin/env bash
set -e
set -x

python src/skyglass_backend/skyglass_backend/tests_pre_start.py

bash src/skyglass_backend/scripts/test.sh "$@"
