#!/bin/sh
set -e

echo "Running Alembic migrations..."
alembic upgrade head

echo "Seeding admin user..."
python seed_admin.py



echo "Starting application..."
exec "$@"