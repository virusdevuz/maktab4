import re

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse


User = get_user_model()


class AccountFlowTests(TestCase):
    password = "StrongPass-123!"

    def test_registration_creates_user_and_logs_in(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "first_name": "Ali",
                "last_name": "Valiyev",
                "email": "ali@example.com",
                "username": "ali",
                "password1": self.password,
                "password2": self.password,
            },
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        user = User.objects.get(email="ali@example.com")
        self.assertEqual(user.username, "ali")
        self.assertEqual(user.first_name, "Ali")
        self.assertEqual(user.last_name, "Valiyev")
        self.assertTrue(user.check_password(self.password))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_registration_has_password_strength_meter(self):
        response = self.client.get(reverse("accounts:register"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-password-meter")
        self.assertContains(response, "data-password-input")
        self.assertContains(response, "data-password-rule=\"special\"")
        self.assertContains(response, "password-meter.js")

    def test_login_with_email(self):
        user = User.objects.create_user(
            username="ali",
            email="ali@example.com",
            password=self.password,
        )
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "ali@example.com", "password": self.password},
        )

        self.assertRedirects(response, reverse("core:home"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_login_with_nickname(self):
        user = User.objects.create_user(
            username="ali",
            email="ali@example.com",
            password=self.password,
        )
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "ali", "password": self.password},
        )

        self.assertRedirects(response, reverse("core:home"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_unknown_account_asks_to_register(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "missing@example.com", "password": "whatever"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bunday akkaunt yo‘q")
        self.assertContains(response, "ro‘yxatdan o‘ting")

    def test_wrong_password_shows_error(self):
        User.objects.create_user(
            username="ali",
            email="ali@example.com",
            password=self.password,
        )
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "ali", "password": "wrong-password"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Parol noto‘g‘ri")

    def test_duplicate_email_and_nickname_are_rejected(self):
        User.objects.create_user(
            username="ali",
            email="ali@example.com",
            password=self.password,
        )

        response = self.client.post(
            reverse("accounts:register"),
            {
                "first_name": "Ali",
                "last_name": "Valiyev",
                "email": "ali@example.com",
                "username": "ali",
                "password1": self.password,
                "password2": self.password,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu email allaqachon ro‘yxatdan o‘tgan.")
        self.assertContains(response, "Bu nikname band.")

    def test_regular_user_is_not_sent_to_staff_area(self):
        User.objects.create_user(
            username="ali",
            email="ali@example.com",
            password=self.password,
        )
        response = self.client.post(
            reverse("accounts:login") + "?next=/dashboard/",
            {"username": "ali", "password": self.password},
        )

        self.assertRedirects(response, reverse("core:home"))

    def test_staff_login_redirects_to_dashboard(self):
        User.objects.create_user(
            username="staff",
            email="staff@example.com",
            password=self.password,
            is_staff=True,
        )
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "staff@example.com", "password": self.password},
        )

        self.assertRedirects(response, reverse("dashboard:home"))

    def test_login_next_returns_to_contact_page(self):
        User.objects.create_user(
            username="ali",
            email="ali@example.com",
            password=self.password,
        )
        response = self.client.post(
            reverse("accounts:login") + "?next=" + reverse("contact:index"),
            {"username": "ali@example.com", "password": self.password},
        )

        self.assertRedirects(response, reverse("contact:index"))

    def test_password_help_page_shows_admin_email(self):
        response = self.client.get(reverse("accounts:password_help"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "virusdev.uz@gmail.com")


class PasswordResetTests(TestCase):
    password = "StrongPass-123!"

    def setUp(self):
        self.user = User.objects.create_user(
            username="reset",
            email="reset@example.com",
            password=self.password,
        )

    def test_password_reset_form_page(self):
        response = self.client.get(reverse("accounts:password_reset"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="email"')

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_password_reset_email_has_branded_html_and_inline_logo(self):
        self.client.post(
            reverse("accounts:password_reset"),
            {"email": self.user.email},
        )

        message = mail.outbox[0]
        self.assertEqual(len(message.alternatives), 1)
        html_body, mimetype = message.alternatives[0]
        self.assertEqual(mimetype, "text/html")
        self.assertIn("Parolni tiklang", html_body)
        self.assertIn("cid:4maktab-logo", html_body)
        self.assertRegex(
            html_body,
            r'href="http://testserver/accounts/parol-tiklash/[^"]+"',
        )

        logo_parts = [
            part
            for part in message.attachments
            if part.get_content_type() == "image/jpeg"
        ]
        self.assertEqual(len(logo_parts), 1)
        self.assertEqual(logo_parts[0]["Content-ID"], "<4maktab-logo>")
        self.assertEqual(logo_parts[0].get_content_disposition(), "inline")

        mime_message = message.message()
        self.assertEqual(mime_message.get_content_type(), "multipart/related")
        self.assertEqual(
            [part.get_content_type() for part in mime_message.iter_parts()],
            ["multipart/alternative", "image/jpeg"],
        )

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_password_reset_email_and_confirm(self):
        response = self.client.post(
            reverse("accounts:password_reset"),
            {"email": self.user.email},
        )

        self.assertRedirects(response, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        match = re.search(
            r"http://testserver(/accounts/parol-tiklash/[^\s]+)",
            mail.outbox[0].body,
        )
        self.assertIsNotNone(match)

        response = self.client.get(match.group(1), follow=True)
        self.assertEqual(response.status_code, 200)
        final_path = response.request["PATH_INFO"]
        response = self.client.post(
            final_path,
            {
                "new_password1": "NewStrongPass-123!",
                "new_password2": "NewStrongPass-123!",
            },
        )

        self.assertRedirects(response, reverse("accounts:password_reset_complete"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewStrongPass-123!"))

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_unknown_email_does_not_reveal_account(self):
        response = self.client.post(
            reverse("accounts:password_reset"),
            {"email": "missing@example.com"},
        )

        self.assertRedirects(response, reverse("accounts:password_reset_done"))
        self.assertEqual(len(mail.outbox), 0)
