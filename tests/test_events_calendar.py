from datetime import date

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.core.models import ApprovalStatus, PublicationStatus, VerificationStatus
from apps.events.models import Event


class EventCalendarTests(TestCase):
    def _event(self, title, **overrides):
        defaults = {
            "title": title,
            "start_date": date(2026, 12, 12),
            "end_date": date(2026, 12, 12),
            "excerpt": f"{title} haqida.",
            "description": f"{title} tavsifi.",
            "status": PublicationStatus.PUBLISHED,
            "verification_status": VerificationStatus.VERIFIED,
            "approval_status": ApprovalStatus.APPROVED,
            "published_at": timezone.now(),
        }
        defaults.update(overrides)
        return Event.objects.create(**defaults)

    def test_calendar_page_shows_public_events(self):
        event = self._event("Ochiq eshiklar kuni")
        hidden = self._event("Qoralama tadbir", status=PublicationStatus.DRAFT)

        response = self.client.get(
            reverse("events:calendar") + "?y=2026&m=12"
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, event.title)
        self.assertNotContains(response, hidden.title)

    def test_ics_export_contains_public_dated_events(self):
        event = self._event("Bitiruvchilar uchrashuvi")
        undated = self._event("Sanasi keyin", start_date=None, end_date=None)
        hidden = self._event("Yashirin tadbir", status=PublicationStatus.DRAFT)

        response = self.client.get(reverse("events:ics"))
        text = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("text/calendar"))
        self.assertIn("BEGIN:VCALENDAR", text)
        self.assertIn("SUMMARY:Bitiruvchilar uchrashuvi", text)
        self.assertIn("DTSTART;VALUE=DATE:20261212", text)
        self.assertNotIn(undated.title, text)
        self.assertNotIn(hidden.title, text)
