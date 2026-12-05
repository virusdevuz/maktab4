from django.urls import path
from django.views.generic import RedirectView

from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    # Public trust pages used by Google OAuth branding verification.  The
    # English paths are canonical; the older Uzbek paths remain as permanent
    # redirects so existing links and search results keep working.
    path("privacy/", views.privacy, name="privacy"),
    path("terms/", views.terms, name="terms"),
    path(
        "maxfiylik/",
        RedirectView.as_view(pattern_name="core:privacy", permanent=True),
        name="privacy_uz",
    ),
    path(
        "shartlar/",
        RedirectView.as_view(pattern_name="core:terms", permanent=True),
        name="terms_uz",
    ),
    path("qulaylik/", views.accessibility, name="accessibility"),
    path("offline/", views.offline, name="offline"),
    path("sw.js", views.service_worker, name="service_worker"),
    path("sayt-xaritasi/", views.site_map, name="site_map"),
    path("db-media/<path:name>", views.db_media, name="db_media"),
]
