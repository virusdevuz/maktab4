"""Import bookkeeping, conflicts and private image review queue."""
from django.conf import settings
from django.db import models

from apps.core.models import ApprovalStatus, PublicationStatus, SourceDocument, VerificationStatus


class ImportBatch(models.Model):
    command = models.CharField(max_length=80)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    dry_run = models.BooleanField(default=False)
    stats = models.JSONField(default=dict, blank=True)
    log = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]
        verbose_name = "Import to'plami"
        verbose_name_plural = "Import to'plamlari"

    def __str__(self):
        return f"{self.command} {self.started_at:%Y-%m-%d %H:%M}"


class ImportedRecord(models.Model):
    class Outcome(models.TextChoices):
        CREATED = "created", "Yaratildi"
        UPDATED = "updated", "Yangilandi"
        DUPLICATE = "duplicate", "Dublikat"
        CONFLICT = "conflict", "Ziddiyat"
        SKIPPED = "skipped", "O'tkazib yuborildi"
        EXCLUDED = "excluded", "Cheklangan / chiqarilmagan"

    batch = models.ForeignKey(ImportBatch, on_delete=models.CASCADE, related_name="records")
    source_document = models.ForeignKey(SourceDocument, on_delete=models.PROTECT, related_name="imported_records")
    entity_type = models.CharField(max_length=80, db_index=True)
    slug = models.CharField(max_length=280, blank=True)
    import_key = models.CharField(max_length=300, unique=True)
    original_json = models.JSONField(default=dict)
    normalized_json = models.JSONField(default=dict)
    source_location = models.JSONField(default=dict)
    checksum = models.CharField(max_length=64, blank=True, db_index=True)
    outcome = models.CharField(max_length=20, choices=Outcome.choices, default=Outcome.CREATED)
    verification_status = models.CharField(
        max_length=24, choices=VerificationStatus.choices, default=VerificationStatus.UNVERIFIED
    )
    approval_status = models.CharField(
        max_length=24, choices=ApprovalStatus.choices, default=ApprovalStatus.NOT_REQUESTED
    )
    published = models.BooleanField(default=False)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["entity_type", "outcome"])]
        verbose_name = "Import yozuvi"
        verbose_name_plural = "Import yozuvlari"

    def __str__(self):
        return f"{self.entity_type}:{self.slug}"


class DataConflict(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Ochiq"
        REVIEW = "review", "Ko'rib chiqilmoqda"
        RESOLVED = "resolved", "Hal qilingan"
        DEFERRED = "deferred", "Keyinroq"
        NOT_A_CONFLICT = "not_conflict", "Ziddiyat emas"

    field_name = models.CharField(max_length=160)
    entity_type = models.CharField(max_length=80)
    entity_slug = models.CharField(max_length=280)
    entity_title = models.CharField(max_length=255, blank=True)
    value_a = models.TextField()
    value_b = models.TextField()
    source_a = models.CharField(max_length=255)
    source_b = models.CharField(max_length=255)
    location_a = models.JSONField(default=dict, blank=True)
    location_b = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN, db_index=True)
    resolution = models.TextField(blank=True)
    resolved_value = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["status", "-created_at"]
        verbose_name = "Ma'lumot ziddiyati"
        verbose_name_plural = "Ma'lumot ziddiyatlari"

    def __str__(self):
        return f"{self.entity_slug}: {self.field_name}"


class ImageReview(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Kutilmoqda"
        APPROVED = "approved", "Tasdiqlangan"
        REJECTED = "rejected", "Rad etilgan"
        DUPLICATE = "duplicate", "Dublikat"
        NEEDS_CONTEXT = "needs_context", "Izoh kerak"

    candidate_file = models.CharField(max_length=300, help_text="private_sources ichidagi nisbiy yo'l")
    sha256 = models.CharField(max_length=64, unique=True)
    width = models.PositiveIntegerField(default=0)
    height = models.PositiveIntegerField(default=0)
    source_document = models.ForeignKey(SourceDocument, null=True, blank=True, on_delete=models.SET_NULL)
    source_paragraph = models.PositiveIntegerField(null=True, blank=True)
    source_relationship_id = models.CharField(max_length=40, blank=True)
    caption_candidate = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    publication_approved = models.BooleanField(default=False)
    media_asset = models.ForeignKey(
        "core.MediaAsset", null=True, blank=True, on_delete=models.SET_NULL, related_name="review_items"
    )
    reviewer_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["status", "source_paragraph", "sha256"]
        verbose_name = "Surat tekshiruvi"
        verbose_name_plural = "Surat tekshiruvi"

    def __str__(self):
        return f"{self.sha256[:10]} — {self.get_status_display()}"
