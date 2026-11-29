from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import MediaAsset, WorkflowModel


class AchievementCategory(models.Model):
    name = models.CharField(max_length=160, unique=True)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=40, blank=True, default="award")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Yutuq toifasi"
        verbose_name_plural = "Yutuq toifalari"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:180]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Achievement(WorkflowModel):
    class Level(models.TextChoices):
        SCHOOL = "school", "Maktab"
        CITY = "city", "Shahar"
        REGION = "region", "Viloyat"
        NATIONAL = "national", "Respublika"
        INTERNATIONAL = "international", "Xalqaro"
        UNKNOWN = "unknown", "Manbada ko'rsatilmagan"

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    year = models.PositiveSmallIntegerField(null=True, blank=True, db_index=True)
    date_text = models.CharField(max_length=160, blank=True)
    category = models.ForeignKey(
        AchievementCategory, null=True, blank=True, on_delete=models.SET_NULL, related_name="achievements"
    )
    level = models.CharField(max_length=20, choices=Level.choices, default=Level.UNKNOWN)
    description = models.TextField(blank=True)
    result = models.CharField(max_length=255, blank=True)
    award = models.CharField(max_length=255, blank=True)
    participant_display = models.CharField(
        max_length=255,
        blank=True,
        help_text="Ommaviy ko'rinadigan, shaxsni aniqlamaydigan tavsif (masalan: '10-sinf o'quvchisi').",
    )
    participants_private = models.TextField(
        blank=True,
        help_text="MAXFIY: ismlar faqat vakolatli administratorga ko'rinadi. Ommaviy shablonlarda chiqarilmaydi.",
    )
    image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    is_featured = models.BooleanField(default=False)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "-year", "title"]
        indexes = [models.Index(fields=["year", "level", "status"])]
        verbose_name = "Yutuq"
        verbose_name_plural = "Yutuqlar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:280]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("achievements:detail", args=[self.slug])
