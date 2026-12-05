from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.test import Client, TestCase
from django.urls import reverse

from apps.accounts.models import UserSession


User = get_user_model()


class SessionManagementTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="session-user",
            email="session@example.com",
            password="StrongPass-123!",
        )

    def test_login_session_is_listed_on_profile(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("accounts:profile"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Faol qurilmalar")
        self.assertContains(response, "Joriy qurilma")
        self.assertEqual(UserSession.objects.filter(user=self.user).count(), 1)

    def test_revoke_other_sessions_keeps_current(self):
        second_client = Client()
        second_client.force_login(self.user)
        second_client.get(reverse("accounts:profile"))
        second_key = second_client.session.session_key

        self.client.force_login(self.user)
        self.client.get(reverse("accounts:profile"))
        current_key = self.client.session.session_key

        response = self.client.post(reverse("accounts:revoke_other_sessions"))

        self.assertRedirects(response, reverse("accounts:profile"))
        self.assertTrue(UserSession.objects.filter(session_key=current_key).exists())
        self.assertFalse(UserSession.objects.filter(session_key=second_key).exists())
        self.assertFalse(Session.objects.filter(session_key=second_key).exists())

    def test_logout_removes_current_session_tracking(self):
        self.client.force_login(self.user)
        self.client.get(reverse("accounts:profile"))
        key = self.client.session.session_key

        self.client.post(reverse("accounts:logout"))

        self.assertFalse(UserSession.objects.filter(session_key=key).exists())
