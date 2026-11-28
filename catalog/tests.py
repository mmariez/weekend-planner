from datetime import date

from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User
from .models import SavedObject
from planning.models import DayPlan


class SavedObjectFeatureTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="owner@example.com",
            password="GoodPassword123!",
            display_name="Владелец",
        )
        self.client.force_authenticate(self.user)

    def test_visit_requires_rating(self):
        obj = SavedObject.objects.create(
            owner=self.user,
            object_type=SavedObject.ObjectType.PLACE,
            title="Музей",
        )
        url = reverse("object-detail", kwargs={"pk": obj.pk})

        response = self.client.patch(url, {"status": "visited"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("personal_rating", response.data)

        response = self.client.patch(url, {
            "status": "visited",
            "personal_rating": 5,
            "visited_at": "2026-11-28",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        obj.refresh_from_db()
        self.assertEqual(obj.status, SavedObject.Status.VISITED)
        self.assertEqual(obj.personal_rating, 5)
        self.assertEqual(obj.visited_at, date(2026, 11, 28))

    def test_legacy_visited_object_without_rating_can_still_be_edited(self):
        obj = SavedObject.objects.create(
            owner=self.user,
            object_type=SavedObject.ObjectType.PLACE,
            title="Старое посещение",
            status=SavedObject.Status.VISITED,
        )
        response = self.client.patch(
            reverse("object-detail", kwargs={"pk": obj.pk}),
            {"comment": "Добавила заметку"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        obj.refresh_from_db()
        self.assertEqual(obj.comment, "Добавила заметку")

    def test_calendar_returns_planned_places_and_events(self):
        SavedObject.objects.create(
            owner=self.user,
            object_type=SavedObject.ObjectType.PLACE,
            title="Кафе",
            planned_visit_date=date(2026, 12, 12),
        )
        SavedObject.objects.create(
            owner=self.user,
            object_type=SavedObject.ObjectType.EVENT,
            title="Фестиваль",
            start_date=date(2026, 12, 10),
            end_date=date(2026, 12, 12),
        )
        response = self.client.get(reverse("calendar"), {"month": "2026-12"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual({item["title"] for item in response.data["items"]}, {"Кафе", "Фестиваль"})

    def test_calendar_includes_day_plans(self):
        DayPlan.objects.create(
            owner=self.user,
            title="Суббота в центре",
            plan_date=date(2026, 12, 12),
        )
        response = self.client.get(reverse("calendar"), {"month": "2026-12"})
        self.assertEqual(response.status_code, 200)
        plan = next(item for item in response.data["items"] if item["kind"] == "plan")
        self.assertEqual(plan["title"], "Суббота в центре")
        self.assertEqual(plan["plan_id"], plan["id"])

    def test_cannot_read_another_users_object(self):
        other = User.objects.create_user(
            email="other@example.com",
            password="GoodPassword123!",
            display_name="Другой",
        )
        obj = SavedObject.objects.create(
            owner=other,
            object_type=SavedObject.ObjectType.PLACE,
            title="Чужое место",
        )
        response = self.client.get(reverse("object-detail", kwargs={"pk": obj.pk}))
        self.assertEqual(response.status_code, 404)
