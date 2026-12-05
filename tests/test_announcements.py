from datetime import timedelta

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.announcements.models import Announcement, AnnouncementCategory
from apps.core.models import ApprovalStatus, PublicationStatus, VerificationStatus


User = get_user_model()


class AnnouncementTests(TestCase):
    def _announcement(self, title, **overrides):
        defaults = {
            "title": title,
            "excerpt": f"{title} haqida qisqa ma'lumot.",
            "body": f"{title} haqida to'liq ma'lumot.",
            "status": PublicationStatus.PUBLISHED,
            "verification_status": VerificationStatus.VERIFIED,
            "approval_status": ApprovalStatus.APPROVED,
            "published_at": timezone.now(),
        }
        defaults.update(overrides)
        return Announcement.objects.create(**defaults)

    def test_public_queryset_hides_unpublished_and_expired(self):
        public = self._announcement("Ommaviy xabar")
        draft = self._announcement("Qoralama", status=PublicationStatus.DRAFT)
        unverified = self._announcement(
            "Tekshirilmagan",
            verification_status=VerificationStatus.UNVERIFIED,
        )
        expired = self._announcement(
            "Muddati o'tgan",
            expires_at=timezone.now() - timedelta(days=1),
        )

        titles = set(Announcement.objects.public().values_list("title", flat=True))
        self.assertIn(public.title, titles)
        self.assertTrue(public.is_public)
        self.assertFalse(expired.is_public)
        for item in (draft, unverified, expired):
            self.assertNotIn(item.title, titles)

    def test_public_index_and_detail_only_show_public_announcements(self):
        public = self._announcement("Ommaviy xabar")
        draft = self._announcement("Qoralama", status=PublicationStatus.DRAFT)
        expired = self._announcement(
            "Muddati o'tgan",
            expires_at=timezone.now() - timedelta(days=1),
        )

        index_response = self.client.get(reverse("announcements:index"))
        self.assertEqual(index_response.status_code, 200)
        self.assertContains(index_response, public.title)
        self.assertNotContains(index_response, draft.title)
        self.assertNotContains(index_response, expired.title)

        self.assertEqual(self.client.get(public.get_absolute_url()).status_code, 200)
        self.assertEqual(self.client.get(draft.get_absolute_url()).status_code, 404)
        self.assertEqual(self.client.get(expired.get_absolute_url()).status_code, 404)

    def test_category_page_filters_announcements(self):
        parents = AnnouncementCategory.objects.create(name="Ota-onalar")
        students = AnnouncementCategory.objects.create(name="O'quvchilar")
        parent_notice = self._announcement("Ota-onalar uchun", category=parents)
        student_notice = self._announcement("Oquvchilar uchun", category=students)

        response = self.client.get(
            reverse("announcements:category", args=[parents.slug])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, parent_notice.title)
        self.assertNotContains(response, student_notice.title)

    def test_expired_published_announcement_is_archived_by_command(self):
        expired = self._announcement(
            "Avtomatik arxiv",
            expires_at=timezone.now() - timedelta(hours=1),
        )
        active = self._announcement(
            "Hali amalda",
            expires_at=timezone.now() + timedelta(days=2),
        )

        call_command("archive_expired_announcements", verbosity=0)

        expired.refresh_from_db()
        active.refresh_from_db()
        self.assertEqual(expired.status, PublicationStatus.ARCHIVED)
        self.assertEqual(active.status, PublicationStatus.PUBLISHED)

    def test_dashboard_shows_expiring_announcements(self):
        staff = User.objects.create_user(
            username="expiry-admin",
            email="expiry-admin@example.com",
            password="StrongPass-123!",
            is_staff=True,
            is_superuser=True,
        )
        expiring = self._announcement(
            "Yaqin muddatli xabar",
            expires_at=timezone.now() + timedelta(days=2),
        )
        self.client.force_login(staff)

        response = self.client.get(reverse("dashboard:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, expiring.title)

    def test_staff_can_manage_announcement_categories_from_dashboard(self):
        staff = User.objects.create_user(
            username="category-admin",
            email="category-admin@example.com",
            password="StrongPass-123!",
            is_staff=True,
        )
        self.client.force_login(staff)

        response = self.client.post(
            reverse("dashboard:announcement_category_create"),
            {"name": "Ota-onalar", "order": "2"},
        )
        self.assertRedirects(response, reverse("dashboard:announcement_categories"))
        category = AnnouncementCategory.objects.get(name="Ota-onalar")
        self.assertEqual(category.slug, "ota-onalar")

        response = self.client.post(
            reverse("dashboard:announcement_category_edit", args=[category.pk]),
            {"name": "Ota-onalar va o‘quvchilar", "order": "1"},
        )
        self.assertRedirects(response, reverse("dashboard:announcement_categories"))
        category.refresh_from_db()
        self.assertEqual(category.name, "Ota-onalar va o‘quvchilar")
        self.assertEqual(category.order, 1)

        response = self.client.post(
            reverse("dashboard:announcement_category_delete", args=[category.pk])
        )
        self.assertRedirects(response, reverse("dashboard:announcement_categories"))
        self.assertFalse(AnnouncementCategory.objects.filter(pk=category.pk).exists())

    def test_staff_can_create_announcement_from_dashboard(self):
        staff = User.objects.create_user(
            username="announcement-admin",
            email="announcement-admin@example.com",
            password="StrongPass-123!",
            is_staff=True,
            is_superuser=True,
        )
        self.client.force_login(staff)

        response = self.client.post(
            reverse("dashboard:content_create", args=["announcements"]),
            {
                "title": "Yangi maktab xabari",
                "category": "",
                "excerpt": "E'lonning qisqa mazmuni.",
                "body": "E'lonning to'liq matni.",
                "is_pinned": "on",
                "expires_at": "",
                "link_url": "",
                "link_label": "",
                "published_at": "",
                "source_note": "",
            },
        )

        self.assertRedirects(
            response,
            f"{reverse('dashboard:content')}?model=announcements",
        )
        announcement = Announcement.objects.get(title="Yangi maktab xabari")
        self.assertEqual(announcement.status, PublicationStatus.PUBLISHED)
        self.assertEqual(
            announcement.verification_status,
            VerificationStatus.VERIFIED,
        )
        self.assertEqual(announcement.approval_status, ApprovalStatus.APPROVED)
        self.assertIsNotNone(announcement.published_at)
        self.assertTrue(announcement.is_pinned)

        public_response = self.client.get(announcement.get_absolute_url())
        self.assertEqual(public_response.status_code, 200)
        self.assertContains(public_response, "Yangi maktab xabari")

    def test_announcement_models_are_registered_in_django_admin(self):
        self.assertTrue(admin.site.is_registered(Announcement))
        self.assertTrue(admin.site.is_registered(AnnouncementCategory))

    def test_sitemap_lists_announcements_index_and_public_detail(self):
        public = self._announcement("Sitemap xabari")
        expired = self._announcement(
            "Sitemap muddati tugagan",
            expires_at=timezone.now() - timedelta(days=1),
        )

        response = self.client.get("/sitemap.xml")
        text = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertIn("/elonlar/", text)
        self.assertIn(public.get_absolute_url(), text)
        self.assertNotIn(expired.get_absolute_url(), text)

    def test_footer_and_header_link_to_announcements(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(response, reverse("announcements:index"))
