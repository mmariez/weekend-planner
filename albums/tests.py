from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User
from catalog.models import SavedObject
from .models import Collection, CollectionObject, Like
from notifications.models import Notification


class SharedCollectionLikeTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="owner@example.com", password="GoodPassword123!", display_name="Автор"
        )
        self.visitor = User.objects.create_user(
            email="visitor@example.com", password="GoodPassword123!", display_name="Гость"
        )
        self.obj = SavedObject.objects.create(
            owner=self.owner,
            object_type=SavedObject.ObjectType.PLACE,
            title="Парк",
        )
        self.collection = Collection.objects.create(
            owner=self.owner, title="Мои места", is_shared=True
        )
        self.membership = CollectionObject.objects.create(
            collection=self.collection, saved_object=self.obj
        )
        self.url = reverse(
            "shared-collection-like",
            kwargs={"token": self.collection.share_token, "object_id": self.obj.pk},
        )

    def test_visitor_can_like_and_owner_receives_notification(self):
        self.client.force_authenticate(self.visitor)
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertTrue(Like.objects.filter(user=self.visitor, saved_object=self.obj).exists())
        notification = Notification.objects.get(
            user=self.owner,
            saved_object=self.obj,
            notification_type=Notification.NotificationType.LIKE_RECEIVED,
        )
        self.assertIn("Гость", notification.message)
        self.assertIn("лайк", notification.message)

    def test_like_is_reflected_in_another_shared_collection_for_same_object(self):
        self.client.force_authenticate(self.visitor)
        self.client.post(self.url, {}, format="json")
        second_collection = Collection.objects.create(
            owner=self.owner, title="Ещё одна подборка", is_shared=True
        )
        CollectionObject.objects.create(
            collection=second_collection, saved_object=self.obj
        )
        response = self.client.get(
            reverse("shared-collection", kwargs={"token": second_collection.share_token})
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["objects"][0]["likes_count"], 1)
        self.assertTrue(response.data["objects"][0]["liked_by_me"])

    def test_share_endpoint_returns_frontend_page_link(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            reverse("collection-share", kwargs={"pk": self.collection.pk}), {}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(f"/shared/{self.collection.share_token}/", response.data["share_url"])
        self.assertNotIn("/api/shared/", response.data["share_url"])

    def test_owner_can_see_likers_in_own_collection(self):
        Like.objects.create(user=self.visitor, saved_object=self.obj)
        self.client.force_authenticate(self.owner)
        response = self.client.get(reverse("collection-detail", kwargs={"pk": self.collection.pk}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["objects"][0]["likes"][0]["user_name"], "Гость")
        self.assertIn("comment", response.data["objects"][0]["saved_object"])

    def test_visitor_can_remove_like(self):
        self.client.force_authenticate(self.visitor)
        self.client.post(self.url, {}, format="json")
        response = self.client.delete(self.url)
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Like.objects.filter(user=self.visitor, saved_object=self.obj).exists())

    def test_owner_cannot_like_own_object(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.url, {}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_shared_collection_contains_like_names(self):
        Like.objects.create(user=self.visitor, saved_object=self.obj)
        response = self.client.get(reverse("shared-collection", kwargs={"token": self.collection.share_token}))
        self.assertEqual(response.status_code, 200)
        entry = response.data["objects"][0]
        self.assertEqual(entry["likes_count"], 1)
        self.assertEqual(entry["likes"], [])
        self.assertNotIn("comment", entry["saved_object"])
        self.assertNotIn("personal_rating", entry["saved_object"])
        self.assertNotIn("visited_at", entry["saved_object"])
