#! /usr/bin/env bash
set -e
set -x

python skyglass_backend/tests_pre_start.py

bash scripts/test.sh "$@"
