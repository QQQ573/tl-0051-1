#!/bin/bash

set -e

echo "Waiting for database..."
python manage.py wait_for_db

echo "Running migrations..."
python manage.py migrate

echo "Creating initial data..."
python manage.py create_initial_data || true

echo "Starting server..."
exec "$@"
