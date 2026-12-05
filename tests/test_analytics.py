from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.analytics.models import PageViewCounter, PageViewReferrer


User = get_user_model()


class AnalyticsTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="analytics-admin",
            email="analytics-admin@example.com",
            password="StrongPass-123!",
            is_staff=True,
            is_superuser=True,
        )

    def test_external_referrer_is_aggregated_without_user_data(self):
        self.client.get(
            reverse("core:home"),
            HTTP_REFERER="https://www.google.com/search?q=4-maktab",
        )

        self.assertTrue(PageViewCounter.objects.filter(path="/").exists())
        referrer = PageViewReferrer.objects.get(host="www.google.com")
        self.assertEqual(referrer.count, 1)

    def test_analytics_page_shows_referrers_and_exports_csv(self):
        self.client.get(
            reverse("core:home"),
            HTTP_REFERER="https://t.me/some_channel",
        )
        self.client.force_login(self.staff)

        response = self.client.get(reverse("dashboard:analytics"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "t.me")

        export = self.client.get(reverse("dashboard:analytics_export"))
        self.assertEqual(export.status_code, 200)
        self.assertTrue(export["Content-Type"].startswith("text/csv"))
        self.assertIn("sahifa", export.content.decode().splitlines()[0])
