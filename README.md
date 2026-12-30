# TripAI

[![CI](https://github.com/madebymarko/TripAI/actions/workflows/ci.yml/badge.svg)](https://github.com/madebymarko/TripAI/actions/workflows/ci.yml)

A Django platform for logging delivery trips, tracking driver availability and reporting on fleet
performance. It was my final-year computer science project at the University of Zimbabwe, designed around the
distribution process at Schweppes Zimbabwe. All people, trips and vehicles in the demo data are invented.

![Dashboard with deliveries, driver availability and on-time rate](docs/screenshots/dashboard.png)

## What it does

- **Trip log:** dispatches, products, routes, trucks and logistics partners, with create, edit and delete history.
- **Three roles:** managers, clerks and drivers each see different parts of the app.
- **Driver availability and leaderboard,** scored from completed trips.
- **Reports:** weekly statistics as CSV and an illustrated PDF, with an optional monthly email.
- **Forecasts:** a Random Forest model per product and route predicts the following week.

| Forecasts | Driver availability |
|---|---|
| ![Product forecast table](docs/screenshots/forecast.png) | ![Driver availability table](docs/screenshots/availability.png) |

## How it works

```mermaid
flowchart LR
  U[Browser] --> G[Gunicorn and WhiteNoise]
  G --> D[Django apps<br/>triplog, drivers, accounts, pages]
  D --> S[(SQLite)]
  M[Management commands] --> S
  M --> P[pandas, scikit-learn, Matplotlib]
  P --> R[CSV, JSON and PDF reports]
  D --> R
```

Python 3.12 · Django 5.2 LTS · pandas · scikit-learn · Matplotlib · SQLite · Docker

```
triplog/              trips, products, routes, statistics, forecasts, reports
  management/commands/  report, forecast and leaderboard jobs
  utils/permissions.py  role checks for views
drivers/              availability, status updates, leaderboard
accounts/             user model and sign-in
docker/               entrypoint and health check
```

## Run it with Docker

```bash
git clone https://github.com/madebymarko/TripAI.git
cd TripAI
docker compose up --build
```

Open http://localhost:8000. The demo trips date from 2025, so move them to the current week or the
dashboard will look empty:

```bash
docker compose exec web python manage.py refresh_demo_dates
```

| Username | Password | Role | Start at |
|---|---|---|---|
| `admin` | `demo1234` | Manager and administrator | `/app/`, `/admin/` |
| `smbiri` | `demo1234` | Clerk | `/app/` |
| `tinotendac` | `demo1234` | Driver | `/availability/` |

These passwords are public. Change them before putting the app anywhere reachable. The other driver
accounts have no usable password.

`docker compose down` stops the app and keeps its data. Add `-v` to also delete the data and start again.

## Run it without Docker

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DEBUG=True
python manage.py migrate
python manage.py runserver
```

`environment.yml` creates the same environment with Conda.

## Useful commands

Run these after `python manage.py`, or `docker compose exec web python manage.py`.

| Command | Purpose |
|---|---|
| `refresh_demo_dates` | Move the demo trips to the current week |
| `generate_predictive_analysis` | Rebuild the forecasts |
| `generate_trip_report` | Create the PDF report |
| `update_leaderboard` | Recalculate driver scores |
| `send_monthly_report --force` | Email the monthly report now |

Settings are listed in [`.env.example`](.env.example). Outside Docker, `SECRET_KEY` is required unless
`DEBUG=True`; the container generates its own. `RUN_SCHEDULER=true` turns on the monthly report job.

## Tests

```bash
ruff check .
python manage.py test
```

Tests cover role checks, trip and delete actions, driver status and statistics. CI also builds the image.

## Limits

- **The forecasts are a demonstration.** There are only 80 trips to learn from, and validation scores (R²) on the
  demo data range from good to worse than guessing the average. Do not use them for real planning.
- SQLite suits one server. A busier deployment should move to PostgreSQL.

## Contributing and licence

Please open an issue and wait for a reply before starting work: see [CONTRIBUTING.md](CONTRIBUTING.md).
The code is source-available under [PolyForm Noncommercial 1.0.0](LICENSE.md). Commercial use needs my
written agreement.
