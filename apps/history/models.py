from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import MediaAsset, WorkflowModel


class HistoricalPeriod(WorkflowModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    start_year = models.PositiveSmallIntegerField(null=True, blank=True)
    end_year = models.PositiveSmallIntegerField(null=True, blank=True)
    subtitle = models.CharField(max_length=255, blank=True)
    summary = models.TextField(blank=True)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    is_editorial_periodisation = models.BooleanField(
        default=True,
        help_text="Davr chegaralari manbadagi voqealar asosida tahririy ajratilgan.",
    )

    class Meta:
        ordering = ["order", "start_year", "title"]
        verbose_name = "Tarixiy davr"
        verbose_name_plural = "Tarixiy davrlar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:220]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("history:period_detail", args=[self.slug])


class HistoricalEvent(WorkflowModel):
    class Importance(models.TextChoices):
        MILESTONE = "milestone", "Muhim bosqich"
        EVENT = "event", "Voqea"
        MEMORY = "memory", "Xotira"

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    year = models.PositiveSmallIntegerField(null=True, blank=True, db_index=True)
    date_text = models.CharField(max_length=160, blank=True)
    period = models.ForeignKey(
        HistoricalPeriod, null=True, blank=True, on_delete=models.SET_NULL, related_name="events"
    )
    summary = models.TextField(blank=True)
    body = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    importance = models.CharField(max_length=16, choices=Importance.choices, default=Importance.EVENT)
    is_featured = models.BooleanField(default=False)
    image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    related_leadership = models.ManyToManyField(
        "leadership.LeadershipProfile", blank=True, related_name="historical_events"
    )
    related_partnerships = models.ManyToManyField(
        "partnerships.Partnership", blank=True, related_name="historical_events"
    )
    sort_key = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["year", "sort_key", "title"]
        indexes = [models.Index(fields=["year", "status"])]
        verbose_name = "Tarixiy voqea"
        verbose_name_plural = "Tarixiy voqealar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:280]
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.year or self.date_text}: {self.title}"

    def get_absolute_url(self):
        return reverse("history:event_detail", args=[self.slug])
