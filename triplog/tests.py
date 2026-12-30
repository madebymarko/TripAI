from io import StringIO
from datetime import timedelta

from django.contrib.admin.models import DELETION, LogEntry
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from triplog.models import Driver, Route, Trip, TripRoute, Truck, TruckCompany
from triplog.stats import calculate_change


class TripFixtureMixin:
    @classmethod
    def setUpTestData(cls):
        cls.users = {}
        for role in ("clerks", "managers", "drivers"):
            user = User.objects.create_user(role, password="pass12345!")
            user.groups.add(Group.objects.create(name=role))
            cls.users[role] = user
        company = TruckCompany.objects.create(name="Haulage Co", contact="000", email="a@example.com", address="Harare")
        cls.truck = Truck.objects.create(plate_number="ABC1234", capacity_kg=1000, truck_company=company, status="Active")
        cls.driver = Driver.objects.create(name="Test Driver", license_number="L1", contact="000")
        cls.route = Route.objects.create(origin="Harare", destination="Gweru", distance_km=275, estimated_time_min=240)

    def make_trip(self, **kwargs):
        defaults = {
            "truck": self.truck,
            "driver": self.driver,
            "clerk": self.users["clerks"],
            "departure_time": timezone.now() - timedelta(hours=5),
        }
        return Trip.objects.create(**{**defaults, **kwargs})


class TripModelTests(TripFixtureMixin, TestCase):
    def test_arrival_completes_trip_and_sets_route_time(self):
        trip = self.make_trip()
        leg = TripRoute.objects.create(trip=trip, route=self.route)
        self.assertEqual(trip.status, "Ongoing")
        self.assertIsNone(leg.actual_time_min)

        trip.arrival_time = trip.departure_time + timedelta(minutes=200)
        trip.save()
        leg.refresh_from_db()
        self.assertEqual(trip.status, "Completed")
        self.assertEqual(leg.actual_time_min, 200)

    def test_calculate_change(self):
        self.assertEqual(calculate_change(150, 100), 50)
        self.assertEqual(calculate_change(5, 0), 100)
        self.assertEqual(calculate_change(0, 0), 0)


class AccessTests(TripFixtureMixin, TestCase):
    def get(self, role, name, **kwargs):
        if role:
            self.client.force_login(self.users[role])
        return self.client.get(reverse(name, kwargs=kwargs or None))

    def test_anonymous_is_sent_to_login_not_looped(self):
        response = self.get(None, "dashboard")
        self.assertRedirects(response, "/accounts/login/?next=/app/")

    def test_driver_is_sent_home_not_looped(self):
        self.assertRedirects(self.get("drivers", "dashboard"), reverse("home"))

    def test_clerk_can_view_but_not_edit_trucks(self):
        self.assertEqual(self.get("clerks", "truck_list").status_code, 200)
        self.assertRedirects(self.get("clerks", "truck_edit", pk=self.truck.pk), reverse("home"))

    def test_manager_can_edit_trucks(self):
        self.assertEqual(self.get("managers", "truck_edit", pk=self.truck.pk).status_code, 200)

    def test_only_managers_see_forecasts(self):
        self.assertEqual(self.get("clerks", "predictive_analysis_api").status_code, 302)


class AuditTests(TripFixtureMixin, TestCase):
    def test_deleting_through_the_site_is_logged(self):
        self.client.force_login(self.users["managers"])
        self.client.post(reverse("route_delete", kwargs={"pk": self.route.pk}))
        self.assertFalse(Route.objects.filter(pk=self.route.pk).exists())
        entry = LogEntry.objects.get(action_flag=DELETION)
        self.assertEqual(entry.user, self.users["managers"])
        self.assertEqual(entry.object_repr, "Harare => Gweru")


class RefreshDemoDatesTests(TripFixtureMixin, TestCase):
    def test_moves_trips_forward_and_keeps_durations(self):
        start = timezone.now() - timedelta(weeks=30)
        trip = self.make_trip(departure_time=start, arrival_time=start + timedelta(hours=4))
        call_command("refresh_demo_dates", stdout=StringIO())
        trip.refresh_from_db()
        self.assertLess(timezone.now() - trip.departure_time, timedelta(weeks=1))
        self.assertEqual(trip.arrival_time - trip.departure_time, timedelta(hours=4))
