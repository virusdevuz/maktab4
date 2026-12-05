from django.core.management.base import BaseCommand

from apps.announcements.services import archive_expired_announcements


class Command(BaseCommand):
    help = "Archive published announcements whose expiry time has passed."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report the number of announcements without changing them.",
        )

    def handle(self, *args, **options):
        if options["dry_run"]:
            from django.utils import timezone

            from apps.announcements.models import Announcement
            from apps.core.models import PublicationStatus

            count = Announcement.objects.filter(
                status=PublicationStatus.PUBLISHED,
                expires_at__isnull=False,
                expires_at__lte=timezone.now(),
            ).count()
            self.stdout.write(f"{count} ta e'lon arxivlanishi kerak (dry-run).")
            return
        count = archive_expired_announcements()
        self.stdout.write(self.style.SUCCESS(f"{count} ta e'lon arxivlandi."))
