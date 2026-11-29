from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import MediaAsset, WorkflowModel


class EventCategory(models.Model):
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Tadbir toifasi"
        verbose_name_plural = "Tadbir toifalari"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:140]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Event(WorkflowModel):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    category = models.ForeignKey(
        EventCategory, null=True, blank=True, on_delete=models.SET_NULL, related_name="events"
    )
    start_date = models.DateField(null=True, blank=True, db_index=True)
    end_date = models.DateField(null=True, blank=True)
    date_text = models.CharField(max_length=160, blank=True)
    time_text = models.CharField(max_length=80, blank=True)
    location = models.CharField(max_length=200, blank=True)
    excerpt = models.TextField(blank=True)
    description = models.TextField(blank=True)
    image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    is_historical = models.BooleanField(default=False)

    class Meta:
        ordering = ["start_date", "date_text", "title"]
        indexes = [models.Index(fields=["status", "start_date"])]
        verbose_name = "Tadbir"
        verbose_name_plural = "Tadbirlar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:280]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("events:detail", args=[self.slug])
