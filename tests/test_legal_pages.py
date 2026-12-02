from django.test import Client, TestCase
from django.urls import reverse


GOOGLEBOT_USER_AGENT = (
    "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"
)


class LegalPageTests(TestCase):
    def assert_public_html(self, response):
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response["Content-Type"].startswith("text/html"))
        self.assertNotIn("Location", response)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_privacy_page_is_public_and_complete(self):
        response = self.client.get("/privacy/")

        self.assert_public_html(response)
        self.assertContains(response, "Maxfiylik va ma’lumotlar siyosati")
        self.assertContains(response, "Google orqali kirish")
        self.assertContains(response, "Google maxfiylik siyosati")
        self.assertContains(response, "cookie fayllar")

    def test_terms_page_is_public_and_complete(self):
        response = self.client.get("/terms/")

        self.assert_public_html(response)
        self.assertContains(response, "Foydalanish shartlari")
        self.assertContains(response, "Google orqali kirish")
        self.assertContains(response, "Maxfiylik siyosati")
        self.assertContains(response, "9. Aloqa")

    def test_legal_pages_open_with_a_completely_empty_cookie_jar(self):
        for path in ("/privacy/", "/terms/"):
            client = Client()
            client.cookies.clear()
            response = client.get(path)

            self.assert_public_html(response)
            self.assertNotIn("sessionid", response.cookies)

    def test_googlebot_can_read_both_pages(self):
        for path in ("/privacy/", "/terms/"):
            response = self.client.get(path, HTTP_USER_AGENT=GOOGLEBOT_USER_AGENT)

            self.assert_public_html(response)
            self.assertContains(response, '<meta name="robots" content="index, follow">')

    def test_old_uzbek_legal_paths_redirect_permanently(self):
        privacy = self.client.get("/maxfiylik/")
        terms = self.client.get("/shartlar/")

        self.assertRedirects(
            privacy,
            "/privacy/",
            status_code=301,
            fetch_redirect_response=False,
        )
        self.assertRedirects(
            terms,
            "/terms/",
            status_code=301,
            fetch_redirect_response=False,
        )

    def test_footer_links_to_privacy_and_terms(self):
        response = self.client.get(reverse("core:home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/privacy/"')
        self.assertContains(response, 'href="/terms/"')

    def test_privacy_explains_google_data_use(self):
        response = self.client.get("/privacy/")

        self.assertContains(
            response,
            "Google’dan faqat ism, familiya, tasdiqlangan email manzili",
        )
        self.assertContains(response, "uchinchi tomonlarga sotilmaydi")
        self.assertContains(response, "reklama maqsadida ulashilmaydi")
        self.assertContains(response, "Google API Services User Data Policy")
        self.assertContains(
            response,
            "Google akkaunt o‘sha hisobga avtomatik ulanadi",
        )
        self.assertContains(
            response,
            "Google hisobingiz sozlamalarida bekor qilishingiz mumkin",
        )

    def test_legal_pages_are_available_in_english(self):
        privacy = self.client.get("/privacy/", HTTP_ACCEPT_LANGUAGE="en")
        terms = self.client.get("/terms/", HTTP_ACCEPT_LANGUAGE="en")

        self.assert_public_html(privacy)
        self.assertContains(privacy, "Privacy Policy")
        self.assertContains(privacy, "Sign in with Google")
        self.assertContains(privacy, "Google privacy policy")
        self.assertContains(terms, "Terms of Service")
        self.assertContains(terms, "General rules")
        self.assertContains(terms, "Nutzungsbedingungen", count=0)

    def test_legal_pages_are_available_in_russian(self):
        response = self.client.get("/terms/", HTTP_ACCEPT_LANGUAGE="ru")

        self.assert_public_html(response)
        self.assertContains(response, "Условия использования")
        self.assertContains(response, "Общие правила")
