# syntax=docker/dockerfile:1

###############################################################################
# Stage 1 — builder
#
# Compiles/installs every Python dependency into a self-contained virtualenv.
# The compiler toolchain lives only in this stage, so it never ships in the
# final image.
###############################################################################
FROM python:3.12-slim AS builder

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_ROOT_USER_ACTION=ignore

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copied on its own so the (slow) dependency layer is cached until
# requirements.txt actually changes.
COPY requirements.txt /tmp/requirements.txt
RUN pip install --upgrade pip && pip install -r /tmp/requirements.txt


###############################################################################
# Stage 2 — runtime
#
# Slim image: interpreter + the prebuilt venv + application code. No compilers,
# no pip cache, no build artefacts.
###############################################################################
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=django_project.settings \
    SQLITE_PATH=/app/data/db.sqlite3

# Unprivileged user — the container never runs as root.
RUN groupadd --gid 1000 app \
    && useradd --uid 1000 --gid app --create-home --shell /bin/bash app

COPY --from=builder /opt/venv /opt/venv

WORKDIR /app
COPY . /app
COPY docker/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# Seed the SQLite database into the directory that the data volume mounts over.
# A named volume is initialised from the image content the first time it is
# used, so a fresh `docker compose up` starts with the demo dataset already in
# place while later runs keep whatever the app has written.
RUN mkdir -p /app/data /app/reports \
    && if [ -f /app/db.sqlite3 ]; then cp /app/db.sqlite3 /app/data/db.sqlite3; fi

# Bake the static files into the image so the container starts fast and can run
# with a read-only application directory.
RUN SECRET_KEY=build-only python manage.py collectstatic --noinput --clear

RUN chown -R app:app /app
USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "/app/docker/healthcheck.py"]

ENTRYPOINT ["entrypoint.sh"]
CMD ["gunicorn", "django_project.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "3", \
     "--timeout", "120", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
