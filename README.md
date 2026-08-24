# HCS-Final-Project

## DESIGN OF A WEB-BASED REAL-TIME DATA MANAGEMENT AND ANALYTICS PLATFORM

This capstone project focuses on designing a web-based real-time logistics data management and analytics platform for Schweppes Zimbabwe Limited (SZL). This will replace the current inefficient, error-prone manual logistic management with a centralized automated platform. The system allows for real-time data logging, analytics, and visualization that shall be useful to distribution clerks, managers, and executives in decision-making. The transport logging, role-based access control, predictive analytics, and automated reporting will be integrated into the platform using an incremental development methodology. The platform’s design integrates modern technologies and data visualization tools to ensure scalability, security and usability

# Setup
## Setup a Conda environment ...

1. Install Miniconda by selecting the installer that fits your OS version. Once it is installed, you may have to restart your terminal (close it and open again).

2. Navigate to this directory in the terminal.

3. Run the following command to create the conda environment:

   ```bash
   conda env create -f environment.yml
   ```

4. Activate the environment:

   ```bash
   conda activate HCS-env
   ```

5. Run the Django development server:

   ```bash
   python manage.py runserver
   ```

---

# Running with Docker

The whole platform ships as a single container image — Python 3.12, all
dependencies, the collected static files and a seeded SQLite database. No
Conda, no local Python install required.

**Prerequisites:** [Docker Desktop](https://docs.docker.com/get-docker/)
(Windows/macOS) or Docker Engine + Compose plugin (Linux).

## Quick start

```bash
cp .env.example .env      # optional — the image ships working defaults
docker compose up --build
```

The app is then available at **http://localhost:8000**.

To stop it:

```bash
docker compose down
```

## Sample accounts

The bundled `db.sqlite3` comes pre-populated with demo data, including 34 user
accounts — one per role, plus 32 drivers. Log in at
**http://localhost:8000/accounts/login/**.

| Username | Password | Role / group | What it can reach |
|---|---|---|---|
| `admin` | `demo1234` | superuser, `managers` | Everything, including the Django admin at `/admin/` |
| `smbiri` | `demo1234` | `clerks` | The trip log and analytics at `/app/`; read-only on logistics partners |
| `tinotendac` | `demo1234` | `drivers` | Driver availability and the leaderboard at `/availability/` |

> [!WARNING]
> These are **demo credentials in a public repository** — treat them as
> already compromised. Before putting this anywhere reachable from the
> internet, change them and rotate `SECRET_KEY` in
> `django_project/settings.py`.

The remaining 31 driver accounts (`mgotami`, `tmoyo`, `tchikowore`, …) keep
their original passwords and are there to make the analytics and leaderboard
views look realistic, not to be logged into. Give one a password you know with:

```bash
docker compose exec web python manage.py changepassword mgotami
```

Or create your own superuser:

```bash
docker compose exec web python manage.py createsuperuser
```

## What happens on `up`

1. **Build** — a two-stage build compiles the dependencies in a throwaway
   `builder` stage and copies only the finished virtualenv into a slim runtime
   image, so no compiler toolchain ships in the final image.
2. **Static files** — `collectstatic` runs at build time and
   [WhiteNoise](https://whitenoise.readthedocs.io/) serves the result straight
   from Gunicorn, so no separate nginx container is needed.
3. **Start** — `docker/entrypoint.sh` applies migrations and ensures the RBAC
   groups (`clerks`, `managers`, `drivers`) exist, then execs Gunicorn.
4. **Health** — a `HEALTHCHECK` polls the app every 30s; `docker ps` reports
   the container as `healthy` once it is serving.

The container runs as the unprivileged user `app` (uid 1000), never root.

## Data persistence

Two named volumes keep state across rebuilds:

| Volume | Mount point | Contents |
|---|---|---|
| `tripai-data` | `/app/data` | `db.sqlite3` |
| `tripai-reports` | `/app/reports` | generated CSV/PDF reports |

Both are seeded from the image the first time they are created, so a fresh
`docker compose up` already contains the demo dataset.

To start over from the shipped database:

```bash
docker compose down -v && docker compose up --build
```

## Common tasks

Regenerate the analytics report:

```bash
docker compose exec web python manage.py generate_trip_report
```

Refresh the driver leaderboard:

```bash
docker compose exec web python manage.py update_leaderboard
```

```bash
docker compose logs -f web
```

Open a shell inside the running container:

```bash
docker compose exec web bash
```

## Configuration

All configuration is read from the environment (see `.env.example`):

| Variable | Default | Purpose |
|---|---|---|
| `DEBUG` | `False` | Django debug mode — leave off outside local debugging |
| `SQLITE_PATH` | `/app/data/db.sqlite3` | Location of the SQLite file |
| `EMAIL_HOST_PASSWORD` | *(empty)* | Gmail app password for report emails; blank disables sending |
| `MONTHLY_REPORT_RECIPIENTS` | *(empty)* | Comma-separated recipient list for the monthly report |

## Running without Compose

```bash
docker build -t tripai:latest .
```

```bash
docker run --rm -p 8000:8000 -v tripai-data:/app/data tripai:latest
```

## Note on scheduled reports

`django-crontab` schedules the monthly report on the host's cron daemon, which
a single-process container does not run. Inside Docker, trigger the job from
the host scheduler instead:

```bash
docker compose exec -T web python manage.py send_monthly_report --force
```
