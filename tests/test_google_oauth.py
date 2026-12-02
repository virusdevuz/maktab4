from unittest.mock import patch
from urllib.parse import unquote

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.models import SocialAccount, SocialLogin

from apps.accounts.adapters import SchoolSocialAccountAdapter


User = get_user_model()


GOOGLE_TEST_SETTINGS = {
    "GOOGLE_CLIENT_ID": "test-client-id",
    "GOOGLE_CLIENT_SECRET": "test-client-secret",
    "SOCIALACCOUNT_PROVIDERS": {
        "google": {
            "APP": {
                "client_id": "test-client-id",
                "secret": "test-client-secret",
                "key": "",
            },
            "SCOPE": ["profile", "email"],
        }
    },
}


class GoogleOAuthTests(TestCase):
    def test_google_callback_matches_google_console(self):
        self.assertEqual(
            reverse("google_callback"),
            "/accounts/google/login/callback/",
        )

    def test_google_button_is_hidden_without_credentials(self):
        with self.settings(GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET=""):
            for name in ("accounts:login", "accounts:register"):
                response = self.client.get(reverse(name))
                self.assertNotContains(response, "Google orqali davom etish")
                self.assertNotContains(response, "accounts/google/login/")

    @override_settings(**GOOGLE_TEST_SETTINGS)
    def test_google_login_starts_oauth_redirect(self):
        response = self.client.post(
            reverse("google_login") + "?process=login",
            {"next": "/"},
        )

        self.assertEqual(response.status_code, 302)
        location = unquote(response["Location"])
        self.assertTrue(location.startswith("https://accounts.google.com/"))
        self.assertIn("redirect_uri=", location)
        self.assertIn("/accounts/google/login/callback/", location)
        self.assertIn("client_id=test-client-id", location)

    @override_settings(**GOOGLE_TEST_SETTINGS)
    def test_google_button_is_shown_on_login_and_registration(self):
        for name in ("accounts:login", "accounts:register"):
            response = self.client.get(reverse(name))
            self.assertContains(response, "Google orqali davom etish")
            self.assertContains(response, "accounts/google/login/")
            self.assertContains(response, "csrfmiddlewaretoken")

    @override_settings(**GOOGLE_TEST_SETTINGS)
    def test_csp_allows_google_oauth_redirect(self):
        response = self.client.get(reverse("accounts:login"))

        self.assertIn(
            "form-action 'self' https://accounts.google.com",
            response["Content-Security-Policy"],
        )

    def test_csp_keeps_form_action_restricted_without_google(self):
        with self.settings(GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET=""):
            response = self.client.get(reverse("accounts:login"))

        csp = response["Content-Security-Policy"]
        self.assertIn("form-action 'self'", csp)
        self.assertNotIn("accounts.google.com", csp)

    def test_allauth_entry_pages_redirect_to_school_pages(self):
        login_response = self.client.get("/accounts/login/")
        register_response = self.client.get("/accounts/signup/")

        self.assertRedirects(
            login_response,
            reverse("accounts:login"),
            fetch_redirect_response=False,
        )
        self.assertRedirects(
            register_response,
            reverse("accounts:register"),
            fetch_redirect_response=False,
        )

    def test_existing_email_is_not_auto_linked(self):
        User.objects.create_user(
            username="local-user",
            email="same@example.com",
            password="StrongPass-123!",
        )
        social_user = User(
            username="",
            email="same@example.com",
            first_name="Google",
            last_name="Person",
        )
        sociallogin = SocialLogin(user=social_user)
        request = RequestFactory().get("/accounts/google/login/")
        adapter = SchoolSocialAccountAdapter()

        self.assertFalse(adapter.is_auto_signup_allowed(request, sociallogin))
        with patch("apps.accounts.adapters.messages.error") as error:
            with self.assertRaises(ImmediateHttpResponse) as raised:
                adapter.pre_social_login(request, sociallogin)

        self.assertEqual(raised.exception.response.url, reverse("accounts:login"))
        error.assert_called_once()

    def test_connect_does_not_steal_another_accounts_email(self):
        current_user = User.objects.create_user(
            username="current-user",
            email="current@example.com",
            password="StrongPass-123!",
        )
        User.objects.create_user(
            username="other-user",
            email="other@example.com",
            password="StrongPass-123!",
        )
        social_user = User(username="", email="other@example.com")
        sociallogin = SocialLogin(user=social_user)
        request = RequestFactory().get("/accounts/google/login/?process=connect")
        request.user = current_user
        adapter = SchoolSocialAccountAdapter()

        with patch("apps.accounts.adapters.messages.error") as error:
            with self.assertRaises(ImmediateHttpResponse) as raised:
                adapter.pre_social_login(request, sociallogin)

        self.assertEqual(
            raised.exception.response.url,
            reverse("accounts:profile"),
        )
        error.assert_called_once()

    @override_settings(**GOOGLE_TEST_SETTINGS)
    def test_connected_google_account_can_be_disconnected_from_profile(self):
        user = User.objects.create_user(
            username="connected-user",
            email="connected@example.com",
            password="StrongPass-123!",
        )
        SocialAccount.objects.create(user=user, provider="google", uid="google-uid")
        self.client.force_login(user)

        response = self.client.get(reverse("accounts:profile"))

        self.assertContains(response, "Google akkauntni uzish")
        self.assertContains(
            response,
            f'action="{reverse("socialaccount_connections")}"',
        )

        account = SocialAccount.objects.get(user=user, provider="google")
        response = self.client.post(
            reverse("socialaccount_connections"),
            {"account": account.pk},
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(SocialAccount.objects.filter(pk=account.pk).exists())

    def test_new_google_user_is_a_regular_user_with_profile(self):
        social_user = User(
            username="",
            email="new-google@example.com",
            first_name="New",
            last_name="Person",
        )
        sociallogin = SocialLogin(
            user=social_user,
            account=SocialAccount(provider="google", uid="google-test-uid"),
        )
        request = RequestFactory().get("/accounts/google/login/callback/")
        request.session = {}
        user = SchoolSocialAccountAdapter().save_user(request, sociallogin)

        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(user.email, "new-google@example.com")
        self.assertEqual(user.first_name, "New")
        self.assertEqual(user.last_name, "Person")
        self.assertTrue(hasattr(user, "profile"))
