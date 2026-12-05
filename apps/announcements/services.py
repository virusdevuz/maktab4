from django.utils import timezone

from .models import Announcement
from apps.core.models import PublicationStatus


def archive_expired_announcements():
    """Move published announcements past their expiry to the archive."""
    now = timezone.now()
    expired = Announcement.objects.filter(
        status=PublicationStatus.PUBLISHED,
        expires_at__isnull=False,
        expires_at__lte=now,
    )
    count = 0
    for announcement in expired.iterator():
        announcement.archive()
        count += 1
    return count
