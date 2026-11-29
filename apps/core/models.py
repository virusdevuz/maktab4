"""Shared publication, verification, provenance and media models.

The school platform deliberately separates three states:
1. editorial status (imported → draft → published → archived),
2. factual verification (unverified → verified or conflict),
3. publication approval for personal data / photographs.

Public queries require all three to be positive. This prevents an editor from
accidentally exposing unverified historical claims or identifiable people.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.text import slugify


class PublicationStatus(models.TextChoices):
    IMPORTED = "imported", "Import qilingan"
    DRAFT = "draft", "Qoralama"
    REQUIRES_VERIFICATION = "needs_verification", "Tekshirish talab etiladi"
    VERIFIED = "verified", "Tekshirilgan"
    APPROVED = "approved", "Nashrga ruxsat berilgan"
    PUBLISHED = "published", "E'lon qilingan"
    ARCHIVED = "archived", "Arxivlangan"


class VerificationStatus(models.TextChoices):
    UNVERIFIED = "unverified", "Tekshirilmagan"
    PENDING = "pending", "Tekshirilmoqda"
    VERIFIED = "verified", "Tasdiqlangan"
    CONFLICT = "conflict", "Ziddiyat mavjud"


class ApprovalStatus(models.TextChoices):
    NOT_REQUESTED = "not_requested", "So'ralmagan"
    PENDING = "pending", "Kutilmoqda"
    APPROVED = "approved", "Ruxsat berilgan"
    REJECTED = "rejected", "Rad etilgan"


class WorkflowQuerySet(models.QuerySet):
    def public(self):
        """Only content that is published, verified and explicitly approved."""
        return self.filter(
            status=PublicationStatus.PUBLISHED,
            verification_status=VerificationStatus.VERIFIED,
            approval_status=ApprovalStatus.APPROVED,
        ).filter(models.Q(published_at__isnull=True) | models.Q(published_at__lte=timezone.now()))

    def visible_for_review(self):
        return self.exclude(status=PublicationStatus.ARCHIVED)

    def needs_verification(self):
        return self.filter(
            models.Q(verification_status__in=[VerificationStatus.UNVERIFIED, VerificationStatus.PENDING])
            | models.Q(approval_status=ApprovalStatus.PENDING)
        )


class WorkflowManager(models.Manager.from_queryset(WorkflowQuerySet)):
    pass


class WorkflowModel(models.Model):
    """Abstract content record with provenance/approval workflow."""

    status = models.CharField(
        max_length=32, choices=PublicationStatus.choices, default=PublicationStatus.IMPORTED, db_index=True
    )
    verification_status = models.CharField(
        max_length=24, choices=VerificationStatus.choices, default=VerificationStatus.UNVERIFIED, db_index=True
    )
    approval_status = models.CharField(
        max_length=24, choices=ApprovalStatus.choices, default=ApprovalStatus.NOT_REQUESTED, db_index=True
    )
    published_at = models.DateTimeField(null=True, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    source_note = models.TextField(
        blank=True,
        help_text="Manba, ruxsat yoki cheklov haqida izoh. Asl matndan farqli, tahririy izoh.",
    )
    import_key = models.CharField(max_length=180, blank=True, default="", db_index=True)

    objects = WorkflowManager()

    class Meta:
        abstract = True

    @property
    def is_public(self) -> bool:
        return (
            self.status == PublicationStatus.PUBLISHED
            and self.verification_status == VerificationStatus.VERIFIED
            and self.approval_status == ApprovalStatus.APPROVED
            and (self.published_at is None or self.published_at <= timezone.now())
        )

    def clean(self):
        super().clean()
        if self.status == PublicationStatus.PUBLISHED:
            if self.verification_status != VerificationStatus.VERIFIED:
                raise ValidationError({"status": "Tekshirilmagan yozuvni e'lon qilib bo'lmaydi."})
            if self.approval_status != ApprovalStatus.APPROVED:
                raise ValidationError({"status": "Nashrga ruxsat berilmagan yozuvni e'lon qilib bo'lmaydi."})

    def mark_verified(self, user, note=""):
        self.verification_status = VerificationStatus.VERIFIED
        self.verified_at = timezone.now()
        self.verified_by = user if getattr(user, "is_authenticated", False) else None
        if self.status in (PublicationStatus.IMPORTED, PublicationStatus.REQUIRES_VERIFICATION):
            self.status = PublicationStatus.VERIFIED
        if note:
            self.source_note = (self.source_note + "\n" + note).strip()
        self.save()

    def mark_approved(self, user, note=""):
        self.approval_status = ApprovalStatus.APPROVED
        self.approved_at = timezone.now()
        self.approved_by = user if getattr(user, "is_authenticated", False) else None
        if self.verification_status != VerificationStatus.VERIFIED:
            raise ValidationError("Avval faktlar tekshirilishi kerak.")
        if note:
            self.source_note = (self.source_note + "\n" + note).strip()
        self.save()

    def publish(self, user=None):
        if self.verification_status != VerificationStatus.VERIFIED:
            raise ValidationError("Tekshirilmagan yozuvni e'lon qilib bo'lmaydi.")
        if self.approval_status != ApprovalStatus.APPROVED:
            raise ValidationError("Nashrga ruxsat berilmagan yozuvni e'lon qilib bo'lmaydi.")
        self.status = PublicationStatus.PUBLISHED
        self.published_at = self.published_at or timezone.now()
        self.save()
        AuditLog.log(user, "publish", self, f"{self} e'lon qilindi")

    def archive(self, user=None):
        self.status = PublicationStatus.ARCHIVED
        self.save()
        AuditLog.log(user, "archive", self, f"{self} arxivlandi")


class SourceDocument(models.Model):
    class Kind(models.TextChoices):
        WORD = "word", "Word hujjati"
        EXCEL = "excel", "Excel jadvali"
        PDF = "pdf", "PDF hujjati"
        IMAGE = "image", "Tasvir"

    key = models.CharField(max_length=40, unique=True)
    title = models.CharField(max_length=255)
    original_filename = models.CharField(max_length=255)
    kind = models.CharField(max_length=16, choices=Kind.choices)
    sha256 = models.CharField(max_length=64, blank=True, db_index=True)
    size_bytes = models.BigIntegerField(default=0)
    paragraph_count = models.PositiveIntegerField(default=0)
    table_count = models.PositiveIntegerField(default=0)
    worksheet_count = models.PositiveIntegerField(default=0)
    image_count = models.PositiveIntegerField(default=0)
    confidentiality = models.CharField(
        max_length=32,
        choices=[
            ("public", "Ochiq manba"),
            ("internal", "Ichki foydalanish"),
            ("confidential", "Maxfiy / shaxsiy ma'lumot"),
        ],
        default="internal",
    )
    stored_path = models.CharField(
        max_length=500,
        blank=True,
        help_text="Faqat administrator uchun; nisbiy maxfiy yo'l. Ommaviy media emas.",
    )
    notes = models.TextField(blank=True)
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["key"]
        verbose_name = "Manba hujjati"
        verbose_name_plural = "Manba hujjatlari"

    def __str__(self):
        return self.title


class SourceReference(models.Model):
    """A single factual claim traced to a location in an original source."""

    source_document = models.ForeignKey(SourceDocument, on_delete=models.PROTECT, related_name="references")
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    object_id = models.PositiveBigIntegerField(null=True, blank=True)
    content_object = GenericForeignKey("content_type", "object_id")
    record_type = models.CharField(max_length=100, blank=True)
    original_value = models.TextField(blank=True)
    display_value = models.TextField(blank=True)
    paragraph_index = models.PositiveIntegerField(null=True, blank=True)
    table_index = models.PositiveIntegerField(null=True, blank=True)
    worksheet_name = models.CharField(max_length=120, blank=True)
    cell_reference = models.CharField(max_length=40, blank=True)
    image_relationship_id = models.CharField(max_length=40, blank=True)
    verification_status = models.CharField(
        max_length=24, choices=VerificationStatus.choices, default=VerificationStatus.UNVERIFIED
    )
    publication_approval = models.CharField(
        max_length=24, choices=ApprovalStatus.choices, default=ApprovalStatus.NOT_REQUESTED
    )
    note = models.TextField(blank=True)
    locator = models.JSONField(default=dict, blank=True)
    imported_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["source_document", "paragraph_index", "id"]
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
            models.Index(fields=["source_document", "paragraph_index"]),
        ]
        verbose_name = "Manba havolasi"
        verbose_name_plural = "Manba havolalari"

    def __str__(self):
        return f"{self.source_document.title} / {self.paragraph_index or self.cell_reference or '—'}"


class PublicationApproval(models.Model):
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveBigIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")
    status = models.CharField(max_length=24, choices=ApprovalStatus.choices, default=ApprovalStatus.PENDING)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Nashr ruxsati"
        verbose_name_plural = "Nashr ruxsatlari"


class VerificationRecord(models.Model):
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveBigIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=40)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Tekshiruv yozuvi"
        verbose_name_plural = "Tekshiruv yozuvlari"


class ContentTranslation(models.Model):
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveBigIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")
    field_name = models.CharField(max_length=80)
    language = models.CharField(
        max_length=8, choices=[("ru", "Русский"), ("en", "English"), ("de", "Deutsch")]
    )
    value = models.TextField()
    status = models.CharField(max_length=24, choices=ApprovalStatus.choices, default=ApprovalStatus.PENDING)
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [("content_type", "object_id", "field_name", "language")]
        verbose_name = "Kontent tarjimasi"
        verbose_name_plural = "Kontent tarjimalari"


class AuditLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=60, db_index=True)
    model_name = models.CharField(max_length=80, blank=True)
    object_id = models.CharField(max_length=80, blank=True)
    summary = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Audit yozuvi"
        verbose_name_plural = "Audit yozuvlari"

    def __str__(self):
        return f"{self.action} — {self.summary[:60]}"

    @classmethod
    def log(cls, user, action, obj=None, summary="", metadata=None):
        return cls.objects.create(
            user=user if getattr(user, "is_authenticated", False) else None,
            action=action,
            model_name=obj.__class__.__name__ if obj is not None else "",
            object_id=str(getattr(obj, "pk", "")) if obj is not None else "",
            summary=summary,
            metadata=metadata or {},
        )


def optimize_upload_name(filename: str) -> str:
    stem, ext = os.path.splitext(os.path.basename(filename))
    safe = slugify(stem)[:80] or "asset"
    return f"{safe}{ext.lower()}"


class DatabaseFile(models.Model):
    """Binary file content stored in the database (Neon PostgreSQL).

    This is the backing store for admin-uploaded images, avatars, logos and
    public documents. Keeping the bytes in PostgreSQL means a fresh deployment
    only needs the database connection; no separate media volume is required.
    """

    name = models.CharField(max_length=500, unique=True)
    content = models.BinaryField(editable=False)
    content_type = models.CharField(max_length=120, blank=True)
    size = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Bazadagi fayl"
        verbose_name_plural = "Bazadagi fayllar"

    def __str__(self):
        return self.name


class MediaAsset(models.Model):
    """A publication-controlled image. Only approved assets are exposed publicly."""

    class ReviewStatus(models.TextChoices):
        REVIEW_REQUIRED = "review_required", "Ko'rib chiqish kerak"
        APPROVED = "approved", "Tasdiqlangan"
        REJECTED = "rejected", "Rad etilgan"
        DUPLICATE = "duplicate", "Dublikat"

    file = models.ImageField(upload_to="public/assets/%Y/%m/")
    original_filename = models.CharField(max_length=255, blank=True)
    sha256 = models.CharField(max_length=64, blank=True, db_index=True)
    width = models.PositiveIntegerField(default=0)
    height = models.PositiveIntegerField(default=0)
    alt_text = models.CharField(max_length=300, blank=True)
    caption = models.TextField(blank=True)
    credit = models.CharField(max_length=200, blank=True, default="Maktab arxivi")
    rights_note = models.CharField(max_length=300, blank=True)
    source_document = models.ForeignKey(SourceDocument, null=True, blank=True, on_delete=models.SET_NULL)
    source_paragraph = models.PositiveIntegerField(null=True, blank=True)
    source_relationship_id = models.CharField(max_length=40, blank=True)
    source_context = models.TextField(blank=True)
    perceptual_hash = models.CharField(max_length=40, blank=True)
    review_status = models.CharField(max_length=24, choices=ReviewStatus.choices, default=ReviewStatus.REVIEW_REQUIRED)
    is_public = models.BooleanField(default=False, db_index=True)
    publication_approval = models.CharField(
        max_length=24, choices=ApprovalStatus.choices, default=ApprovalStatus.NOT_REQUESTED
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Media aktivi"
        verbose_name_plural = "Media aktivlari"

    def __str__(self):
        return self.alt_text or self.caption[:60] or self.original_filename

    @property
    def public(self):
        return self.is_public and self.review_status == self.ReviewStatus.APPROVED and self.publication_approval == ApprovalStatus.APPROVED

    def compute_hash(self):
        if not self.file:
            return
        h = hashlib.sha256()
        for chunk in self.file.chunks():
            h.update(chunk)
        self.sha256 = h.hexdigest()
        try:
            from PIL import Image
            with self.file.open("rb") as fh:
                im = Image.open(fh)
                self.width, self.height = im.size
        except Exception:
            pass


class SiteSettings(models.Model):
    """Editable site identity. Empty contact values are shown as unavailable."""

    logo = models.ImageField(
        upload_to="public/site/",
        blank=True,
        help_text="Sayt sarlavhasida ko'rinadigan logo. Bo'sh bo'lsa, '4' belgisi ishlatiladi.",
    )
    site_name = models.CharField(max_length=200, default="4-maktab")
    site_title = models.CharField(max_length=255, default="Buxoro shahridagi 4-son umumta'lim maktabi")
    interface_slogan = models.CharField(max_length=180, default="Tarix, ta'lim va kelajak")
    meta_description = models.TextField(
        blank=True,
        default="Buxoro shahridagi 4-son umumta'lim maktabining tarixi, ustozlari va xalqaro hamkorligi.",
    )
    address = models.CharField(max_length=300, blank=True)
    maps_url = models.URLField(
        blank=True,
        help_text="Manzil bosilganda ochiladigan xarita havolasi.",
    )
    phone = models.CharField(max_length=80, blank=True)
    email = models.EmailField(blank=True)
    telegram_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)
    announcement = models.CharField(max_length=300, blank=True)
    footer_note = models.CharField(max_length=300, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Sayt sozlamalari"
        verbose_name_plural = "Sayt sozlamalari"

    def __str__(self):
        return self.site_title

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
