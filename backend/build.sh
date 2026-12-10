#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
DATABASE_URL="${DIRECT_DATABASE_URL:-$DATABASE_URL}" python manage.py migrate --no-input
python manage.py collectstatic --no-input
