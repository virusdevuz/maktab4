from django.contrib.sites.models import Site
from django.test import TestCase
from django.utils import timezone

from apps.core.models import ApprovalStatus, PublicationStatus, VerificationStatus
from apps.news.models import NewsArticle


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

    def test_language_query_and_hreflang_are_available(self):
        response = self.client.get("/", {"lang": "en"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<html lang="en"')
        self.assertContains(response, 'hreflang="en"')

    def test_news_detail_has_article_structured_data(self):
        article = NewsArticle.objects.create(
            title="Struktura testi",
            excerpt="Struktura testi haqida.",
            body="Matn.",
            status=PublicationStatus.PUBLISHED,
            verification_status=VerificationStatus.VERIFIED,
            approval_status=ApprovalStatus.APPROVED,
            published_at=timezone.now(),
        )

        response = self.client.get(article.get_absolute_url())

        self.assertContains(response, '"@type": "NewsArticle"')
        self.assertContains(response, '"@type": "BreadcrumbList"')
        self.assertContains(response, 'property="og:type" content="article"')

    def test_offline_page_and_service_worker_are_available(self):
        offline_response = self.client.get("/offline/")
        worker_response = self.client.get("/sw.js")

        self.assertEqual(offline_response.status_code, 200)
        self.assertContains(offline_response, "Internet aloqasi yo‘q")
        self.assertEqual(worker_response.status_code, 200)
        self.assertTrue(
            worker_response["Content-Type"].startswith("application/javascript")
        )
        self.assertContains(worker_response, "CACHE_NAME")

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
