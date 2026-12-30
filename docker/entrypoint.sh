#!/bin/sh
# Container entrypoint: bring the database up to date, then hand over to the
# process named by CMD (gunicorn by default, or anything passed to `docker run`).
set -e

# Without a SECRET_KEY from the environment, create one per installation and keep
# it on the data volume so sessions survive restarts. settings.py reads the file.
if [ -z "$SECRET_KEY" ]; then
    KEY_FILE="$(dirname "$SQLITE_PATH")/.secret_key"
    if [ ! -s "$KEY_FILE" ]; then
        (umask 077 && python -c "import secrets; print(secrets.token_urlsafe(50))" > "$KEY_FILE")
    fi
fi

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
