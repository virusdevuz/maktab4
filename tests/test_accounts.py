from django.contrib.auth import get_user_model
from django.test import TestCase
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
