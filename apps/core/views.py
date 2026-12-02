"""Public core pages: landing, trust pages and error handlers."""
from __future__ import annotations

from io import BytesIO

from django.db.models import Count, Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache

from apps.achievements.models import Achievement
from apps.events.models import Event
from apps.gallery.models import GalleryAlbum
from apps.history.models import HistoricalEvent, HistoricalPeriod
from apps.leadership.models import LeadershipProfile
from apps.news.models import NewsArticle
from apps.partnerships.models import InternationalProject, Partnership
from apps.school.models import EducationalDirection, SchoolFact, SchoolProfile
from apps.teachers.models import TeacherProfile
from apps.core.models import MediaAsset

from .models import DatabaseFile, SiteSettings


def _public_assets():
    return MediaAsset.objects.filter(
        is_public=True,
        review_status=MediaAsset.ReviewStatus.APPROVED,
        publication_approval="approved",
    )


def home(request):
    site = SiteSettings.load()
    profile = SchoolProfile.load()
    facts = SchoolFact.objects.public().order_by("order")[:6]
    periods = HistoricalPeriod.objects.public().order_by("order", "start_year")
    milestones = HistoricalEvent.objects.public().filter(is_featured=True).order_by("year", "sort_key")[:7]
    directors = LeadershipProfile.objects.public().filter(role="director")[:4]
    achievements = Achievement.objects.public().filter(is_featured=True)[:6]
    partnerships = Partnership.objects.public()[:6]
    projects = InternationalProject.objects.public()[:3]
    albums = GalleryAlbum.objects.public().filter(is_featured=True)[:4]
    gallery_images = (
        _public_assets()
        .filter(gallery_uses__isnull=False)
        .select_related("source_document")
        .distinct()[:7]
    )
    hero = _public_assets().filter(alt_text__icontains="maktab binosi").first()
    if hero is None:
        hero = _public_assets().first()
    latest_news = NewsArticle.objects.public()[:3]
    historical_events = Event.objects.public().filter(is_historical=True).order_by("-start_date", "title")[:4]
    context = {
        "site": site,
        "profile": profile,
        "facts": facts,
        "periods": periods,
        "milestones": milestones,
        "directors": directors,
        "achievements": achievements,
        "partnerships": partnerships,
        "projects": projects,
        "albums": albums,
        "gallery_images": gallery_images,
        "hero": hero,
        "latest_news": latest_news,
        "historical_events": historical_events,
        "meta_title": "Bosh sahifa",
        "meta_description": site.meta_description,
        "canonical_path": request.path,
        "current_year": timezone.now().year,
    }
    return render(request, "core/home.html", context)


def privacy(request):
    context = {
        "meta_title": "Maxfiylik va ma'lumotlar siyosati",
        "meta_description": "Shaxsiy ma'lumotlar, Google orqali kirish, cookie fayllar va arxiv materiallarini nashr etish qoidalari.",
        "canonical_path": request.path,
    }
    return render(request, "core/privacy.html", context)


def terms(request):
    context = {
        "meta_title": "Foydalanish shartlari",
        "meta_description": "4-maktab saytidan foydalanish qoidalari, akkaunt xavfsizligi va Google orqali kirish shartlari.",
        "canonical_path": request.path,
    }
    return render(request, "core/terms.html", context)


def accessibility(request):
    context = {
        "meta_title": "Qulaylik va foydalanish",
        "meta_description": "Saytning ko'rish qobiliyati, klaviatura va kontrast bo'yicha qulaylik imkoniyatlari.",
        "canonical_path": request.path,
    }
    return render(request, "core/accessibility.html", context)


def site_map(request):
    from django.urls import get_resolver

    sections = [
        ("Maktab", [("school:index", "Maktab haqida"), ("school:education", "Ta'lim yo'nalishlari"), ("school:facts", "Tasdiqlangan faktlar")]),
        ("Tarix", [("history:index", "Tarixiy xronika"), ("history:timeline", "Vaqt chizig'i")]),
        ("Jamoa", [("leadership:index", "Rahbariyat arxivi"), ("teachers:index", "Ustozlar")]),
        ("Natijalar", [("achievements:index", "Yutuqlar"), ("partnerships:index", "Xalqaro hamkorlik"), ("partnerships:projects", "Xalqaro loyihalar")]),
        ("Hayot", [("news:index", "Yangiliklar"), ("announcements:index", "E'lonlar"), ("events:index", "Tadbirlar"), ("gallery:index", "Galereya")]),
        (
            "Resurslar",
            [
                ("library:index", "Kutubxona"),
                ("core:privacy", "Maxfiylik"),
                ("core:terms", "Foydalanish shartlari"),
            ],
        ),
    ]
    context = {
        "sections": sections,
        "meta_title": "Sayt xaritasi",
        "meta_description": "Saytning barcha bo'limlari va sahifalari.",
        "canonical_path": request.path,
    }
    return render(request, "core/site_map.html", context)


def db_media(request, name):
    """Serve admin-uploaded files stored in the database."""
    name = name.replace("\\", "/")
    if name.startswith("avatars/"):
        if not (request.user.is_authenticated and request.user.is_staff):
            raise Http404
        cache = "private, max-age=300"
    elif name.startswith("public/"):
        cache = "public, max-age=86400"
    else:
        raise Http404
    obj = get_object_or_404(DatabaseFile, name=name)
    response = FileResponse(
        BytesIO(bytes(obj.content)),
        content_type=obj.content_type or "application/octet-stream",
    )
    response["Cache-Control"] = cache
    return response


def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /dashboard/",
        "Disallow: /admin/",
        "Disallow: /accounts/",
        "Disallow: /qidiruv/",
        "Disallow: /private_media/",
        "Disallow: /private_sources/",
        f"Sitemap: {request.build_absolute_uri(reverse('sitemap'))}",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")


@never_cache
def error_400(request, exception=None):
    return render(request, "errors/400.html", status=400)


@never_cache
def error_403(request, exception=None):
    return render(request, "errors/403.html", status=403)


@never_cache
def error_404(request, exception=None):
    return render(request, "errors/404.html", status=404)


@never_cache
def error_500(request):
    return render(request, "errors/500.html", status=500)
