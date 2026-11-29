from io import StringIO

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.achievements.models import Achievement
from apps.core.models import SourceReference
from apps.events.models import Event
from apps.gallery.models import GalleryAlbum
from apps.graduates.models import GraduateProfile
from apps.history.models import HistoricalEvent
from apps.leadership.models import LeadershipProfile
from apps.library.models import ArchiveDocument
from apps.partnerships.models import InternationalProject, Partnership
from apps.school.models import SchoolFact, SchoolProfile
from apps.source_import.models import ImageReview
from apps.teachers.models import TeacherProfile


class SeededSiteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command(
            "seed_authentic",
            "--skip-images",
            "--skip-image-review",
            verbosity=0,
            stdout=StringIO(),
        )

    def test_expected_public_counts(self):
        self.assertEqual(SchoolFact.objects.public().count(), 8)
        self.assertEqual(TeacherProfile.objects.public().count(), 13)
        self.assertEqual(HistoricalEvent.objects.public().count(), 25)
        self.assertEqual(LeadershipProfile.objects.public().count(), 10)
        self.assertEqual(Partnership.objects.public().count(), 7)
        self.assertEqual(InternationalProject.objects.public().count(), 5)
        self.assertEqual(Achievement.objects.public().count(), 12)
        self.assertEqual(GalleryAlbum.objects.public().count(), 6)
        self.assertEqual(ArchiveDocument.objects.public().count(), 5)
        self.assertEqual(Event.objects.public().filter(is_historical=True).count(), 6)

    def test_teachers_are_public_and_have_source_links(self):
        self.assertTrue(TeacherProfile.objects.public().filter(full_name__icontains="Shtelli").exists())
        self.assertTrue(TeacherProfile.objects.public().filter(teacher_status="former").exists())
        for teacher in TeacherProfile.objects.public():
            content_type = ContentType.objects.get_for_model(teacher)
            self.assertTrue(
                SourceReference.objects.filter(
                    content_type=content_type, object_id=teacher.pk
                ).exists(),
                teacher.full_name,
            )

    def test_historical_events_have_source_links(self):
        for event in HistoricalEvent.objects.public():
            content_type = ContentType.objects.get_for_model(event)
            self.assertTrue(
                SourceReference.objects.filter(
                    content_type=content_type, object_id=event.pk
                ).exists(),
                event.title,
            )

    def test_school_profile_has_source_link(self):
        profile = SchoolProfile.load()
        content_type = ContentType.objects.get_for_model(profile)
        self.assertTrue(
            SourceReference.objects.filter(
                content_type=content_type, object_id=profile.pk
            ).exists()
        )

    def test_current_director_is_not_assumed(self):
        self.assertFalse(LeadershipProfile.objects.public().filter(is_current=True).exists())
        radjabova = LeadershipProfile.objects.public().get(slug="radjabova-zamira-istamovna")
        self.assertFalse(radjabova.is_current)
        self.assertIn("tasdiqlan", radjabova.source_note.lower())

    def test_graduate_profiles_are_private_drafts(self):
        self.assertEqual(GraduateProfile.objects.public().count(), 0)
        self.assertEqual(
            GraduateProfile.objects.exclude(status="published").count(), 8
        )

    def test_private_student_names_are_not_in_public_achievement_page(self):
        response = self.client.get(reverse("achievements:index"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        for private_name in (
            "Usmonov Abdunosir",
            "Karimova Sabrina",
            "Xudaykulov Mirfayz",
            "Radjabova Feruza",
        ):
            self.assertNotIn(private_name, html)

    def test_private_names_are_stored_for_admin(self):
        achievement = Achievement.objects.get(import_key="seed:ac:ido")
        self.assertIn("Usmonov Abdunosir", achievement.participants_private)

    def test_removed_public_pages_return_404(self):
        for path in ("/bitiruvchilar/", "/hujjatlar/", "/manbalar/"):
            self.assertEqual(self.client.get(path).status_code, 404, path)

    def test_home_teachers_search_and_language(self):
        home = self.client.get(reverse("core:home"))
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, "Bir maktab")

        teachers = self.client.get(reverse("teachers:index"))
        self.assertEqual(teachers.status_code, 200)
        self.assertContains(teachers, "Shtelli")

        search = self.client.get(reverse("search:results"), {"q": "Shtelli"})
        self.assertEqual(search.status_code, 200)
        self.assertContains(search, "Shtelli")

        language = self.client.post(
            reverse("set_language"),
            {"language": "ru", "next": "/"},
        )
        self.assertEqual(language.status_code, 302)
        self.assertEqual(language.cookies["django_language"].value, "ru")

    def test_error_page(self):
        response = self.client.get("/bu-sahifa-yoq/")
        self.assertEqual(response.status_code, 404)

    def test_login_page_renders_site_settings(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "4-maktab")

    def test_contact_page_has_address_and_social_links(self):
        response = self.client.get(reverse("contact:index"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Улица Низомий, 1, Bukhara, Узбекистан")
        self.assertContains(response, "https://maps.app.goo.gl/G1kdgYHMTkZwdRJZA")
        self.assertContains(
            response, "https://www.instagram.com/buxoroshahar_4_maktab/reels/"
        )
        self.assertContains(response, "https://t.me/navoiyschool")

    def test_dashboard_requires_staff_and_uses_custom_login(self):
        response = self.client.get(reverse("dashboard:home"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

        user = get_user_model().objects.create_user(
            username="staff",
            password="test-password-123",
            is_staff=True,
        )
        self.client.force_login(user)
        dashboard = self.client.get(reverse("dashboard:home"))
        self.assertEqual(dashboard.status_code, 200)

    def test_image_review_traversal_is_blocked(self):
        user = get_user_model().objects.create_user(
            username="staff-media",
            password="test-password-123",
            is_staff=True,
        )
        self.client.force_login(user)
        item = ImageReview.objects.create(
            candidate_file="../originals/secret.txt",
            sha256="f" * 64,
        )
        response = self.client.get(reverse("dashboard:private_image", args=[item.pk]))
        self.assertEqual(response.status_code, 404)
