from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.analytics.models import SearchQueryLog
from apps.announcements.models import Announcement
from apps.core.models import ApprovalStatus, PublicationStatus, VerificationStatus
from apps.news.models import NewsArticle


class SearchImprovementTests(TestCase):
    def _announcement(self, title):
        return Announcement.objects.create(
            title=title,
            excerpt=f"{title} haqida.",
            body=f"{title} matni.",
            status=PublicationStatus.PUBLISHED,
            verification_status=VerificationStatus.VERIFIED,
            approval_status=ApprovalStatus.APPROVED,
            published_at=timezone.now(),
        )

    def test_announcement_type_filter_and_query_log(self):
        announcement = self._announcement("Ota-onalar yigilishi")

        response = self.client.get(
            reverse("search:results"),
            {"q": "yigilishi", "turi": "announcements"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, announcement.title)
        log = SearchQueryLog.objects.latest("created_at")
        self.assertEqual(log.query, "yigilishi")
        self.assertGreater(log.results_count, 0)

    def test_year_filter_limits_results(self):
        NewsArticle.objects.create(
            title="Yil filtri testi",
            excerpt="Yil filtri.",
            body="Yil filtri matni.",
            status=PublicationStatus.PUBLISHED,
            verification_status=VerificationStatus.VERIFIED,
            approval_status=ApprovalStatus.APPROVED,
            published_at=timezone.now(),
        )

        current = self.client.get(
            reverse("search:results"),
            {"q": "Yil filtri", "yil": timezone.now().year},
        )
        old = self.client.get(
            reverse("search:results"),
            {"q": "Yil filtri", "yil": 1999},
        )

        self.assertContains(current, "Yil filtri testi")
        self.assertNotContains(old, "Yil filtri testi")

    def test_typo_fallback_finds_close_title(self):
        NewsArticle.objects.create(
            title="Bitiruvchilar uchrashuvi",
            excerpt="Bitiruvchilar uchun uchrashuv.",
            body="Uchrashuv matni.",
            status=PublicationStatus.PUBLISHED,
            verification_status=VerificationStatus.VERIFIED,
            approval_status=ApprovalStatus.APPROVED,
            published_at=timezone.now(),
        )

        response = self.client.get(
            reverse("search:results"),
            {"q": "Bitiruvchilar uchrashvu"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bitiruvchilar uchrashuvi")
