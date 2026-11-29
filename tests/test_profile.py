import shutil
import tempfile
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.accounts.models import UserProfile


User = get_user_model()
password = "StrongPass-123!"


def image_upload(name="avatar.png"):
    buffer = BytesIO()
    Image.new("RGB", (32, 32), "navy").save(buffer, format="PNG")
    buffer.seek(0)
    return SimpleUploadedFile(name, buffer.read(), content_type="image/png")


class ProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="ali",
            email="ali@example.com",
            password=password,
            first_name="Ali",
            last_name="Valiyev",
        )
        self.other = User.objects.create_user(
            username="vali",
            email="vali@example.com",
            password=password,
        )

    def test_profile_requires_login(self):
        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)
        self.assertIn("next=", response.url)

    def test_profile_page_and_update(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Mening profilim")

        response = self.client.post(
            reverse("accounts:profile"),
            {
                "first_name": "Alisher",
                "last_name": "Valiyev",
                "email": "alisher@example.com",
                "birth_year": 1990,
                "gender": "male",
                "bio": "Tarix o‘qituvchisi.",
                "address": "Buxoro, Nizomiy ko‘chasi",
                "profession": "O‘qituvchi",
            },
        )

        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        profile = UserProfile.objects.get(user=self.user)
        self.assertEqual(self.user.first_name, "Alisher")
        self.assertEqual(self.user.email, "alisher@example.com")
        self.assertEqual(profile.birth_year, 1990)
        self.assertEqual(profile.gender, UserProfile.Gender.MALE)
        self.assertEqual(profile.address, "Buxoro, Nizomiy ko‘chasi")
        self.assertEqual(profile.profession, "O‘qituvchi")
        self.assertEqual(profile.bio, "Tarix o‘qituvchisi.")

    def test_profile_rejects_duplicate_email(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("accounts:profile"),
            {
                "first_name": "Ali",
                "last_name": "Valiyev",
                "email": "vali@example.com",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu email boshqa foydalanuvchida ro‘yxatdan o‘tgan.")
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "ali@example.com")

    def test_avatar_upload_and_protected_view(self):
        media_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media_root, True)
        with override_settings(MEDIA_ROOT=media_root):
            self.client.force_login(self.user)
            response = self.client.post(
                reverse("accounts:profile"),
                {
                    "first_name": "Ali",
                    "last_name": "Valiyev",
                    "email": "ali@example.com",
                    "gender": "unspecified",
                    "avatar": image_upload(),
                },
            )
            self.assertRedirects(response, reverse("accounts:profile"))
            profile = UserProfile.objects.get(user=self.user)
            self.assertTrue(profile.avatar)
            self.assertEqual(
                self.client.get(reverse("accounts:avatar", args=[self.user.pk])).status_code,
                200,
            )

            self.client.force_login(self.other)
            self.assertEqual(
                self.client.get(reverse("accounts:avatar", args=[self.user.pk])).status_code,
                404,
            )

            self.client.force_login(self.user)
            self.client.post(reverse("accounts:profile"), {
                "first_name": "Ali",
                "last_name": "Valiyev",
                "email": "ali@example.com",
                "gender": "unspecified",
                "remove_avatar": "on",
            })
            profile.refresh_from_db()
            self.assertFalse(profile.avatar)

    def test_admin_badge_only_for_staff(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, reverse("accounts:profile"))
        self.assertNotContains(response, "admin-badge.png")

        admin = User.objects.create_user(
            username="staff",
            email="staff@example.com",
            password=password,
            is_staff=True,
        )
        self.client.force_login(admin)
        response = self.client.get(reverse("core:home"))
        self.assertContains(response, "admin-badge.png")
