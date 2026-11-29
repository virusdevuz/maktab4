from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import MediaAsset, WorkflowModel


class SchoolProfile(models.Model):
    """Single verified institutional profile. Unknown contact data stays blank."""

    name_uz = models.CharField(max_length=255, default="Buxoro shahridagi 4-son umumta'lim maktabi")
    name_ru = models.CharField(max_length=255, blank=True)
    name_en = models.CharField(max_length=255, blank=True)
    historical_name = models.CharField(max_length=255, blank=True, default="Alisher Navoiy nomidagi 4-o'rta maktab")
    commemorative_name = models.CharField(
        max_length=255, blank=True, default="Friedrich Schiller nomidagi maktab"
    )
    founded_year = models.PositiveSmallIntegerField(null=True, blank=True, default=1954)
    founded_text = models.CharField(
        max_length=120, blank=True, default="1954–1955 o'quv yili"
    )
    founder = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=120, blank=True, default="Buxoro shahri")
    address = models.CharField(max_length=300, blank=True)
    phone = models.CharField(max_length=80, blank=True)
    email = models.EmailField(blank=True)
    summary = models.TextField(blank=True)
    mission = models.TextField(blank=True)
    languages = models.CharField(max_length=255, blank=True, default="Nemis tili, ingliz tili")
    public_notes = models.TextField(blank=True)
    cover = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Maktab profili"
        verbose_name_plural = "Maktab profili"

    def __str__(self):
        return self.name_uz

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Department(models.Model):
    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_public = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Bo'lim"
        verbose_name_plural = "Bo'limlar"

    def __str__(self):
        return self.name


class Subject(models.Model):
    name = models.CharField(max_length=120, unique=True)
    name_ru = models.CharField(max_length=120, blank=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    description = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Fan"
        verbose_name_plural = "Fanlar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:140]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class EducationalDirection(WorkflowModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    summary = models.TextField(blank=True)
    description = models.TextField(blank=True)
    grades = models.CharField(max_length=80, blank=True)
    languages = models.CharField(max_length=200, blank=True)
    icon = models.CharField(max_length=40, blank=True, default="book-open")
    order = models.PositiveSmallIntegerField(default=0)
    image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["order", "title"]
        verbose_name = "Ta'lim yo'nalishi"
        verbose_name_plural = "Ta'lim yo'nalishlari"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:220]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("school:direction_detail", args=[self.slug])


class SchoolFact(WorkflowModel):
    """A single verified fact suitable for a homepage statistic."""

    label = models.CharField(max_length=160)
    value = models.CharField(max_length=80)
    unit = models.CharField(max_length=40, blank=True)
    note = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "label"]
        verbose_name = "Tasdiqlangan fakt"
        verbose_name_plural = "Tasdiqlangan faktlar"

    def __str__(self):
        return f"{self.label}: {self.value}"
