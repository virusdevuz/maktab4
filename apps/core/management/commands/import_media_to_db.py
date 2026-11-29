"""Copy legacy media files from ``media/`` into PostgreSQL (Neon).

After switching to ``DatabaseStorage`` every admin-uploaded file lives in
``core_databasefile``. This command imports files that still exist on disk so
the public site keeps working after the storage switch.
"""
from __future__ import annotations

import mimetypes
from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.core.management.base import BaseCommand

from apps.accounts.models import UserProfile
from apps.core.models import DatabaseFile, MediaAsset, SiteSettings
from apps.documents.models import PublicDocument
from apps.library.models import ArchiveDocument


class Command(BaseCommand):
    help = "Import existing media/ files into DatabaseFile (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be imported without writing to the database.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        legacy = FileSystemStorage(location=settings.MEDIA_ROOT)
        targets = []

        for asset in MediaAsset.objects.exclude(file=""):
            targets.append(("MediaAsset", asset.file.name))
        for profile in UserProfile.objects.exclude(avatar=""):
            targets.append(("UserProfile.avatar", profile.avatar.name))
        site = SiteSettings.load()
        if site.logo:
            targets.append(("SiteSettings.logo", site.logo.name))
        for document in ArchiveDocument.objects.exclude(file=""):
            targets.append(("ArchiveDocument", document.file.name))
        for document in PublicDocument.objects.exclude(file=""):
            targets.append(("PublicDocument", document.file.name))

        imported = 0
        skipped = 0
        missing = 0
        for label, raw_name in targets:
            name = raw_name.replace("\\", "/")
            if DatabaseFile.objects.filter(name=name).exists():
                skipped += 1
                continue
            try:
                path = Path(legacy.path(name))
            except Exception:
                missing += 1
                self.stderr.write(f"MISSING {label}: {name}")
                continue
            if not path.exists():
                missing += 1
                self.stderr.write(f"MISSING {label}: {name}")
                continue
            data = path.read_bytes()
            content_type = mimetypes.guess_type(name)[0] or "application/octet-stream"
            if dry_run:
                self.stdout.write(f"WOULD IMPORT {label}: {name} ({len(data)} bytes)")
            else:
                DatabaseFile.objects.create(
                    name=name,
                    content=data,
                    content_type=content_type,
                    size=len(data),
                )
                self.stdout.write(f"IMPORTED {label}: {name} ({len(data)} bytes)")
            imported += 1

        verb = "would import" if dry_run else "imported"
        self.stdout.write(
            self.style.SUCCESS(
                f"{verb} {imported}, skipped {skipped}, missing {missing} "
                f"(target {len(targets)})"
            )
        )
