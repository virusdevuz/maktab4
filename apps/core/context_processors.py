from django.conf import settings
from django.db.models import Count, Q

from .models import SiteSettings


def site_context(request):
    site = SiteSettings.load()
    user_profile = None
    if request.user.is_authenticated:
        user_profile = getattr(request.user, "profile", None)
    return {
        "site": site,
        "current_language": getattr(request, "LANGUAGE_CODE", "uz"),
        "is_authenticated": request.user.is_authenticated,
        "user_profile": user_profile,
    }


def oauth_context(request):
    """Expose OAuth availability to the templates without hardcoding keys."""
    return {
        "google_oauth_enabled": bool(
            getattr(settings, "GOOGLE_CLIENT_ID", "")
            and getattr(settings, "GOOGLE_CLIENT_SECRET", "")
        ),
    }


def navigation(request):
    """Navigation is driven by real routes and published counts only."""
    from apps.history.models import HistoricalEvent
    from apps.news.models import NewsArticle
    from apps.gallery.models import GalleryAlbum

    return {
        "nav_item_count": {
            "history": HistoricalEvent.objects.public().count(),
            "news": NewsArticle.objects.public().count(),
            "gallery": GalleryAlbum.objects.public().count(),
        },
    }
