import os

from django.apps import AppConfig


class TriplogConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "triplog"

    def ready(self):
        # Opt-in, and for a single process only: each process that starts a
        # scheduler would send its own copy of the monthly report.
        if os.environ.get("RUN_SCHEDULER", "").lower() == "true":
            from .scheduler import start_scheduler

            start_scheduler()
