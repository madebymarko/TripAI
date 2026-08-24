#!/bin/sh
# Container entrypoint: bring the database up to date, then hand over to the
# process named by CMD (gunicorn by default, or anything passed to `docker run`).
set -e

echo "[entrypoint] applying database migrations..."
python manage.py migrate --noinput

# Django groups/permissions used by the role-based access control. The command
# is idempotent, so it is safe to run on every start.
if python manage.py help setup_groups >/dev/null 2>&1; then
    echo "[entrypoint] ensuring RBAC groups exist..."
    python manage.py setup_groups || echo "[entrypoint] setup_groups skipped"
fi

echo "[entrypoint] starting: $*"
exec "$@"
