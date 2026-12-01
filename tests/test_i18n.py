from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class LanguageSwitcherTests(TestCase):
    def test_public_header_shows_language_switcher_before_navigation(self):
        response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-language-switcher")
        self.assertContains(response, 'id="language-switcher-select"')
        self.assertContains(response, 'value="ru"')
        self.assertContains(response, 'value="en"')
        self.assertContains(response, 'value="de"')
        self.assertLess(
            response.content.find(b"data-language-switcher"),
            response.content.find(b"<nav"),
        )

    def test_dashboard_uses_selected_language(self):
        staff = User.objects.create_user(
            username="language-staff",
            password="StrongPass-123!",
            is_staff=True,
        )
        self.client.force_login(staff)
        self.client.cookies[settings.LANGUAGE_COOKIE_NAME] = "ru"

        response = self.client.get(reverse("dashboard:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Панель управления")
        self.assertContains(response, "Обзор")
        self.assertNotContains(response, "Boshqaruv paneli")

    def test_django_admin_has_language_switcher(self):
        admin = User.objects.create_superuser(
            username="language-admin",
            email="language-admin@example.com",
            password="StrongPass-123!",
        )
        self.client.force_login(admin)

        response = self.client.get("/admin/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="admin-language"')
        self.assertContains(response, 'value="ru"')
