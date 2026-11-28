from uuid import uuid4

from django.test import TestCase
from django.urls import reverse


class FrontendPageTests(TestCase):
    def test_homepage_renders_weekend_planner(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Weekend Planner")
        self.assertContains(response, 'id="calendar-view"')
        self.assertContains(response, 'id="plans-view"')

    def test_shared_collection_page_receives_token(self):
        token = uuid4()
        response = self.client.get(
            reverse("shared-collection-page", kwargs={"token": token})
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'data-shared-token="{token}"')
