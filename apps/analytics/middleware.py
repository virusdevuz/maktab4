"""Privacy-friendly aggregate page counters. No IP address or user identity is stored."""
from __future__ import annotations

from urllib.parse import urlparse

from django.db.models import F
from django.utils import timezone

from .models import PageViewCounter, PageViewReferrer

SKIP_PREFIXES = (
    "/admin/",
    "/dashboard/",
    "/accounts/",
    "/static/",
    "/media/",
    "/private_media/",
    "/i18n/",
    "/favicon",
    "/robots.txt",
    "/sitemap.xml",
)


class PageViewMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if (
            request.method == "GET"
            and response.status_code == 200
            and "text/html" in response.get("Content-Type", "")
            and not any(request.path.startswith(prefix) for prefix in SKIP_PREFIXES)
        ):
            path = request.path[:500]
            day = timezone.localdate()
            try:
                counter, created = PageViewCounter.objects.get_or_create(path=path, day=day, defaults={"count": 1})
                if not created:
                    PageViewCounter.objects.filter(pk=counter.pk).update(count=F("count") + 1)
            except Exception:
                # Analytics must never break a public page.
                pass
            referrer_host = urlparse(request.META.get("HTTP_REFERER", "")).netloc.lower()
            if referrer_host and referrer_host != request.get_host().lower():
                try:
                    referrer, created = PageViewReferrer.objects.get_or_create(
                        host=referrer_host[:255],
                        day=day,
                        defaults={"count": 1},
                    )
                    if not created:
                        PageViewReferrer.objects.filter(pk=referrer.pk).update(
                            count=F("count") + 1
                        )
                except Exception:
                    # Referrer analytics is optional and must never break a page.
                    pass
        return response
