from datetime import date

from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import SavedObject
from .models import Notification


class NotificationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="notifications@example.com", password="GoodPassword123!", display_name="Пользователь"
        )
        self.client.force_authenticate(self.user)

    def test_due_planned_visit_is_delivered_in_app(self):
        obj = SavedObject.objects.create(
            owner=self.user,
            object_type=SavedObject.ObjectType.PLACE,
            title="Ботанический сад",
            planned_visit_date=date.today(),
        )
        response = self.client.get(reverse("notification-list"))
        self.assertEqual(response.status_code, 200)
        notification = Notification.objects.get(
            user=self.user,
            saved_object=obj,
            notification_type=Notification.NotificationType.PLANNED_VISIT,
        )
        self.assertIsNotNone(notification.in_app_delivered_at)
        self.assertEqual(response.data["unread_count"], 1)

    def test_event_ending_today_creates_in_app_reminder(self):
        obj = SavedObject.objects.create(
            owner=self.user,
            object_type=SavedObject.ObjectType.EVENT,
            title="Городской фестиваль",
            end_date=date.today(),
        )
        response = self.client.get(reverse("notification-list"))
        self.assertEqual(response.status_code, 200)
        notification = Notification.objects.get(
            user=self.user,
            saved_object=obj,
            notification_type=Notification.NotificationType.EVENT_END_DAY,
        )
        self.assertIsNotNone(notification.in_app_delivered_at)

    def test_mark_notification_as_read(self):
        obj = SavedObject.objects.create(
            owner=self.user,
            object_type=SavedObject.ObjectType.PLACE,
            title="Ботанический сад",
            planned_visit_date=date.today(),
        )
        self.client.get(reverse("notification-list"))
        notification = Notification.objects.get(user=self.user, saved_object=obj)
        response = self.client.post(reverse("notification-read", kwargs={"pk": notification.pk}), {}, format="json")
        self.assertEqual(response.status_code, 200)
        notification.refresh_from_db()
        self.assertIsNotNone(notification.read_at)
