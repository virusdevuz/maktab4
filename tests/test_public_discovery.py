from django.contrib.sites.models import Site
from django.test import TestCase


class PublicDiscoveryTests(TestCase):
    def test_sitemap_uses_request_scheme_and_hides_private_pages(self):
        response = self.client.get("/sitemap.xml")

        self.assertEqual(response.status_code, 200)
        text = response.content.decode()
        self.assertIn(f"http://{Site.objects.get_current().domain}/", text)
        self.assertNotIn("/dashboard/", text)
        self.assertNotIn("/bitiruvchilar/", text)
        self.assertNotIn("/hujjatlar/", text)
        self.assertNotIn("/manbalar/", text)

    def test_favicon_redirects_to_svg(self):
        response = self.client.get("/favicon.ico")

        self.assertEqual(response.status_code, 301)
        self.assertEqual(response.url, "/static/img/favicon.svg")

    def test_robots_txt_hides_private_areas(self):
        response = self.client.get("/robots.txt")

        self.assertEqual(response.status_code, 200)
        text = response.content.decode()
        for path in (
            "/dashboard/",
            "/admin/",
            "/accounts/",
            "/private_sources/",
            "/private_media/",
        ):
            self.assertIn(f"Disallow: {path}", text)
