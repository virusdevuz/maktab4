"""Public sitemap definitions. Only verified, approved records are listed."""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.achievements.models import Achievement
from apps.announcements.models import Announcement
from apps.events.models import Event
from apps.gallery.models import GalleryAlbum
from apps.history.models import HistoricalEvent, HistoricalPeriod
from apps.leadership.models import LeadershipProfile
from apps.library.models import ArchiveDocument
from apps.news.models import NewsArticle
from apps.partnerships.models import InternationalProject, Partnership
from apps.school.models import EducationalDirection
from apps.teachers.models import TeacherProfile


class StaticSitemap(Sitemap):
    # Follow the request scheme; production is HTTPS via SECURE_PROXY_SSL_HEADER.
    protocol = None
    changefreq = "monthly"
    priority = 0.7

    def items(self):
        return [
            "core:home",
            "school:index",
            "school:education",
            "school:facts",
            "history:index",
            "history:timeline",
            "leadership:index",
            "teachers:index",
            "achievements:index",
            "partnerships:index",
            "partnerships:projects",
            "news:index",
            "announcements:index",
            "events:index",
            "gallery:index",
            "library:index",
            "contact:index",
            "core:privacy",
            "core:terms",
            "core:accessibility",
            "core:site_map",
        ]

    def location(self, item):
        return reverse(item)


class _PublishedSitemap(Sitemap):
    protocol = None
    changefreq = "monthly"
    priority = 0.6

    def lastmod(self, item):
        return getattr(item, "published_at", None) or getattr(item, "updated_at", None)


class HistorySitemap(_PublishedSitemap):
    def items(self):
        return HistoricalEvent.objects.public()


class PeriodSitemap(_PublishedSitemap):
    def items(self):
        return HistoricalPeriod.objects.public()


class LeadershipSitemap(_PublishedSitemap):
    def items(self):
        return LeadershipProfile.objects.public()


class TeacherSitemap(_PublishedSitemap):
    def items(self):
        return TeacherProfile.objects.public()


class AchievementSitemap(_PublishedSitemap):
    def items(self):
        return Achievement.objects.public()


class PartnershipSitemap(_PublishedSitemap):
    def items(self):
        return Partnership.objects.public()


class ProjectSitemap(_PublishedSitemap):
    def items(self):
        return InternationalProject.objects.public()


class NewsSitemap(_PublishedSitemap):
    def items(self):
        return NewsArticle.objects.public()


class AnnouncementSitemap(_PublishedSitemap):
    def items(self):
        return Announcement.objects.public()


class EventSitemap(_PublishedSitemap):
    def items(self):
        return Event.objects.public()


class GallerySitemap(_PublishedSitemap):
    def items(self):
        return GalleryAlbum.objects.public()


class LibrarySitemap(_PublishedSitemap):
    def items(self):
        return ArchiveDocument.objects.public()


class DirectionSitemap(_PublishedSitemap):
    def items(self):
        return EducationalDirection.objects.public()


SITEMAPS = {
    "static": StaticSitemap,
    "history": HistorySitemap,
    "periods": PeriodSitemap,
    "leadership": LeadershipSitemap,
    "teachers": TeacherSitemap,
    "achievements": AchievementSitemap,
    "partnerships": PartnershipSitemap,
    "projects": ProjectSitemap,
    "news": NewsSitemap,
    "announcements": AnnouncementSitemap,
    "events": EventSitemap,
    "gallery": GallerySitemap,
    "library": LibrarySitemap,
    "directions": DirectionSitemap,
}
