from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.templatetags.static import static as static_url
from django.urls import include, path
from django.views.generic import RedirectView

from apps.core.sitemaps import SITEMAPS
from apps.core.views import error_400, error_403, error_404, error_500, robots_txt

admin.site.site_header = "4-maktab boshqaruv paneli"
admin.site.site_title = "4-maktab admin"
admin.site.index_title = "Maktab platformasi"

urlpatterns = [
    path(
        "favicon.ico",
        RedirectView.as_view(url=static_url("img/favicon.svg"), permanent=True),
    ),
    path("admin/", admin.site.urls),
    path("i18n/", include("django.conf.urls.i18n")),
    # allauth's own entry pages live under /accounts/.  Keep the project's
    # existing Uzbek login/register pages as the public entry points.
    path(
        "accounts/login/",
        RedirectView.as_view(pattern_name="accounts:login", permanent=False),
    ),
    path(
        "accounts/signup/",
        RedirectView.as_view(pattern_name="accounts:register", permanent=False),
    ),
    path("accounts/", include("allauth.urls")),
    path("accounts/", include("apps.accounts.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("", include("apps.core.urls")),
    path("maktab/", include("apps.school.urls")),
    path("tarix/", include("apps.history.urls")),
    path("rahbariyat/", include("apps.leadership.urls")),
    path("ustozlar/", include("apps.teachers.urls")),
    path("yutuqlar/", include("apps.achievements.urls")),
    path("xalqaro/", include("apps.partnerships.urls")),
    path("yangiliklar/", include("apps.news.urls")),
    path("elonlar/", include("apps.announcements.urls")),
    path("tadbirlar/", include("apps.events.urls")),
    path("galereya/", include("apps.gallery.urls")),
    path("kutubxona/", include("apps.library.urls")),
    path("boglanish/", include("apps.contact.urls")),
    path("qidiruv/", include("apps.search.urls")),
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("robots.txt", robots_txt, name="robots_txt"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

handler400 = error_400
handler403 = error_403
handler404 = error_404
handler500 = error_500
