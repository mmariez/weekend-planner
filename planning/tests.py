from datetime import date

from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import SavedObject
from .models import DayPlan, DayPlanItem


class DayPlanTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="planner@example.com", password="GoodPassword123!", display_name="Планировщик"
        )
        self.client.force_authenticate(self.user)
        self.obj = SavedObject.objects.create(
            owner=self.user,
            object_type=SavedObject.ObjectType.PLACE,
            title="Книжный магазин",
        )

    def test_create_plan_and_add_item(self):
        response = self.client.post(reverse("plan-list-create"), {
            "title": "Суббота в центре",
            "plan_date": "2026-12-12",
            "description": "Прогулка и кофе",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        plan_id = response.data["id"]
        response = self.client.post(reverse("plan-item-create", kwargs={"plan_pk": plan_id}), {
            "saved_object_id": self.obj.pk,
            "scheduled_time": "12:30",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        plan = DayPlan.objects.get(pk=plan_id)
        self.assertEqual(plan.items.count(), 1)
        self.assertEqual(plan.items.first().scheduled_time.strftime("%H:%M"), "12:30")

    def test_new_item_appends_after_gaps_in_positions(self):
        plan = DayPlan.objects.create(owner=self.user, title="План", plan_date=date(2026, 12, 12))
        first = DayPlanItem.objects.create(plan=plan, saved_object=self.obj, position=2)
        second_obj = SavedObject.objects.create(
            owner=self.user, object_type=SavedObject.ObjectType.ACTIVITY, title="Квест"
        )
        response = self.client.post(
            reverse("plan-item-create", kwargs={"plan_pk": plan.pk}),
            {"saved_object_id": second_obj.pk},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        new_item = DayPlanItem.objects.get(plan=plan, saved_object=second_obj)
        self.assertEqual(new_item.position, 3)

    def test_item_patch_rejects_unknown_fields(self):
        plan = DayPlan.objects.create(owner=self.user, title="План", plan_date=date(2026, 12, 12))
        item = DayPlanItem.objects.create(plan=plan, saved_object=self.obj)
        response = self.client.patch(
            reverse("plan-item-detail", kwargs={"plan_pk": plan.pk, "item_pk": item.pk}),
            {"saved_object_id": 999},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_cannot_add_another_users_object(self):
        plan = DayPlan.objects.create(owner=self.user, title="План", plan_date=date(2026, 12, 12))
        other = User.objects.create_user(
            email="other@example.com", password="GoodPassword123!", display_name="Другой"
        )
        foreign_object = SavedObject.objects.create(
            owner=other,
            object_type=SavedObject.ObjectType.PLACE,
            title="Чужой объект",
        )
        response = self.client.post(reverse("plan-item-create", kwargs={"plan_pk": plan.pk}), {
            "saved_object_id": foreign_object.pk,
        }, format="json")
        self.assertEqual(response.status_code, 404)
