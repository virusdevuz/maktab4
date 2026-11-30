import shutil
import tempfile
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.accounts.models import UserProfile
from apps.contact.models import ContactMessage
from apps.core.models import ApprovalStatus, MediaAsset, PublicationStatus, VerificationStatus
from apps.gallery.models import GalleryAlbum, GalleryImage
from apps.leadership.models import LeadershipProfile


User = get_user_model()
password = "StrongPass-123!"


def image_upload(name="test.png"):
    buffer = BytesIO()
    Image.new("RGB", (16, 16), "teal").save(buffer, format="PNG")
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type="image/png")


class DashboardAdminTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.media_root = tempfile.mkdtemp()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.media_root, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password=password,
            is_staff=True,
            is_superuser=True,
            first_name="Admin",
            last_name="User",
        )
        self.member = User.objects.create_user(
            username="member",
            email="member@example.com",
            password=password,
            first_name="Member",
            last_name="User",
        )

    def test_regular_user_cannot_open_dashboard(self):
        self.client.force_login(self.member)
        response = self.client.get(reverse("dashboard:home"), follow=True)

        self.assertRedirects(response, reverse("core:home"))
        self.assertContains(response, "faqat administratorlar uchun")

    def test_staff_can_open_dashboard(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Umumiy ko‘rinish")

    def test_admin_link_is_visible_only_to_staff(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, reverse("dashboard:home"))

        self.client.force_login(self.member)
        response = self.client.get(reverse("core:home"))
        self.assertNotContains(response, reverse("dashboard:home"))

    def test_staff_can_promote_member_to_admin(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("dashboard:user_role", args=[self.member.pk]),
            {"role": "admin"},
        )

        self.assertRedirects(response, reverse("dashboard:users"))
        self.member.refresh_from_db()
        self.assertTrue(self.member.is_staff)

        self.client.force_login(self.member)
        self.assertEqual(self.client.get(reverse("dashboard:home")).status_code, 200)

    def test_staff_can_reset_user_password(self):
        self.client.force_login(self.admin)
        with patch(
            "apps.dashboard.views.secrets.token_urlsafe",
            return_value="TempPass-123!",
        ):
            response = self.client.post(
                reverse("dashboard:user_password_reset", args=[self.member.pk]),
                follow=True,
            )

        self.member.refresh_from_db()
        self.assertTrue(self.member.check_password("TempPass-123!"))
        self.assertContains(response, "TempPass-123!")
        self.assertTrue(UserProfile.objects.get(user=self.member).must_change_password)

    def test_regular_user_cannot_reset_password(self):
        self.client.force_login(self.member)
        response = self.client.post(
            reverse("dashboard:user_password_reset", args=[self.admin.pk]),
            follow=True,
        )

        self.assertRedirects(response, reverse("core:home"))
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password(password))

    def test_staff_cannot_change_own_role(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("dashboard:user_role", args=[self.admin.pk]),
            {"role": "user"},
            follow=True,
        )

        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_staff)
        self.assertContains(response, "O‘z huquqingizni o‘zgartira olmaysiz")

    def test_superuser_role_cannot_be_changed(self):
        other_superuser = User.objects.create_superuser(
            username="owner",
            email="owner@example.com",
            password=password,
        )
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("dashboard:user_role", args=[other_superuser.pk]),
            {"role": "user"},
            follow=True,
        )

        other_superuser.refresh_from_db()
        self.assertTrue(other_superuser.is_staff)
        self.assertContains(response, "Superuser huquqini bu sahifada o‘zgartirib bo‘lmaydi")

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_staff_can_create_and_publish_leader_with_image(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("dashboard:content_create", args=["leaders"]),
            {
                "full_name": "Test Rahbar",
                "role": "director",
                "role_detail": "Test lavozimi",
                "start_year": 2020,
                "end_year": 2026,
                "biography": "Test biografiyasi.",
                "order": 0,
                "image_upload": image_upload(),
                "image_alt": "Test rahbar surati",
            },
        )

        self.assertRedirects(
            response,
            reverse("dashboard:content") + "?model=leaders",
        )
        leader = LeadershipProfile.objects.get(full_name="Test Rahbar")
        self.assertEqual(leader.status, PublicationStatus.PUBLISHED)
        self.assertEqual(leader.verification_status, VerificationStatus.VERIFIED)
        self.assertEqual(leader.approval_status, ApprovalStatus.APPROVED)
        self.assertIsNotNone(leader.image)
        self.assertTrue(leader.image.is_public)
        self.assertEqual(leader.image.review_status, MediaAsset.ReviewStatus.APPROVED)
        self.assertContains(self.client.get(reverse("leadership:index")), "Test Rahbar")

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_staff_can_edit_and_delete_leader(self):
        leader = LeadershipProfile.objects.create(
            full_name="Eski Rahbar",
            role=LeadershipProfile.Role.DIRECTOR,
        )
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("dashboard:content_edit", args=["leaders", leader.pk]),
            {
                "full_name": "Yangi Rahbar",
                "role": "director",
                "role_detail": "Yangi lavozim",
                "biography": "Yangilangan matn.",
                "order": 0,
            },
        )
        self.assertRedirects(
            response,
            reverse("dashboard:content") + "?model=leaders",
        )
        leader.refresh_from_db()
        self.assertEqual(leader.full_name, "Yangi Rahbar")
        self.assertEqual(leader.status, PublicationStatus.PUBLISHED)

        response = self.client.post(
            reverse("dashboard:content_delete", args=["leaders", leader.pk])
        )
        self.assertRedirects(
            response,
            reverse("dashboard:content") + "?model=leaders",
        )
        self.assertFalse(LeadershipProfile.objects.filter(pk=leader.pk).exists())

    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_staff_can_add_gallery_image(self):
        album = GalleryAlbum.objects.create(
            title="Test albom",
            category=GalleryAlbum.Category.SCHOOL_LIFE,
        )
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("dashboard:gallery_image_add", args=[album.pk]),
            {
                "caption": "Test surat",
                "order": 0,
                "image_upload": image_upload(),
                "image_alt": "Test albom surati",
            },
        )

        self.assertRedirects(
            response,
            reverse("dashboard:content_edit", args=["gallery", album.pk]),
        )
        image = GalleryImage.objects.get(album=album)
        self.assertTrue(image.asset.is_public)
        self.assertEqual(image.asset.review_status, MediaAsset.ReviewStatus.APPROVED)


class ContactAuthTests(TestCase):
    password = "StrongPass-123!"

    def test_anonymous_contact_post_redirects_to_login(self):
        response = self.client.post(
            reverse("contact:index"),
            {
                "name": "Mehmon",
                "email": "guest@example.com",
                "subject": "Savol",
                "message": "Assalomu alaykum.",
            },
            follow=True,
        )

        self.assertRedirects(
            response,
            reverse("accounts:login") + "?next=" + reverse("contact:index"),
        )
        self.assertContains(response, "Murojaat yuborish uchun tizimga kiring")
        self.assertFalse(ContactMessage.objects.exists())

    def test_anonymous_contact_page_shows_login_prompt(self):
        response = self.client.get(reverse("contact:index"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Murojaat yuborish uchun kiring")
        self.assertNotContains(response, 'name="message"')

    def test_logged_in_contact_post_is_saved_with_user(self):
        user = User.objects.create_user(
            username="member",
            email="member@example.com",
            password=self.password,
            first_name="Member",
        )
        self.client.force_login(user)
        response = self.client.post(
            reverse("contact:index"),
            {
                "name": "Member User",
                "email": "member@example.com",
                "subject": "Taklif",
                "message": "Maktab uchun taklif.",
            },
        )

        self.assertRedirects(response, reverse("contact:success"))
        message = ContactMessage.objects.get()
        self.assertEqual(message.user, user)
        self.assertEqual(message.subject, "Taklif")
