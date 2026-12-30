from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F, Max
from django.utils import timezone

from triplog.models import Trip


class Command(BaseCommand):
    help = "Move every trip forward by whole weeks so the newest one is recent. For demo data only."

    @transaction.atomic
    def handle(self, *args, **options):
        newest = Trip.objects.aggregate(newest=Max("departure_time"))["newest"]
        weeks = (timezone.now() - newest).days // 7 if newest else 0
        if weeks < 1:
            self.stdout.write("Trips are already recent; nothing to change.")
            return
        shift = timedelta(weeks=weeks)
        count = Trip.objects.update(departure_time=F("departure_time") + shift, arrival_time=F("arrival_time") + shift)
        self.stdout.write(self.style.SUCCESS(f"Moved {count} trips forward by {weeks} weeks."))
