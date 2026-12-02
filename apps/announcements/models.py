from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from apps.core.models import MediaAsset, WorkflowModel, WorkflowQuerySet


class AnnouncementCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "E'lon toifasi"
        verbose_name_plural = "E'lon toifalari"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:140]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class AnnouncementQuerySet(WorkflowQuerySet):
    def public(self):
        """Published announcements, excluding expired notices."""
        return super().public().filter(
            models.Q(expires_at__isnull=True) | models.Q(expires_at__gte=timezone.localdate())
        )


class AnnouncementManager(models.Manager.from_queryset(AnnouncementQuerySet)):
    pass


class Announcement(WorkflowModel):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    category = models.ForeignKey(
        AnnouncementCategory,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="announcements",
    )
    excerpt = models.TextField(blank=True)
    body = models.TextField(blank=True)
    cover = models.ForeignKey(
        MediaAsset,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    is_pinned = models.BooleanField(default=False)
    expires_at = models.DateField(null=True, blank=True, db_index=True)
    link_url = models.URLField(blank=True)
    link_label = models.CharField(max_length=120, blank=True)

    objects = AnnouncementManager()

    class Meta:
        ordering = ["-is_pinned", "-published_at", "-id"]
        indexes = [models.Index(fields=["status", "-published_at"])]
        verbose_name = "E'lon"
        verbose_name_plural = "E'lonlar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:280]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    @property
    def is_expired(self):
        return bool(self.expires_at and self.expires_at < timezone.localdate())

    @property
    def is_public(self):
        return super().is_public and not self.is_expired

    def get_absolute_url(self):
        return reverse("announcements:detail", args=[self.slug])
