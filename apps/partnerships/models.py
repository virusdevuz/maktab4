from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import MediaAsset, WorkflowModel


class Partnership(WorkflowModel):
    class Kind(models.TextChoices):
        SCHOOL = "school", "Maktab / gimnaziya"
        UNIVERSITY = "university", "Universitet"
        INSTITUTION = "institution", "Ta'lim tashkiloti"
        CITY = "city", "Shahar hokimligi"
        OTHER = "other", "Boshqa"

    name = models.CharField(max_length=255)
    original_name = models.CharField(max_length=255, blank=True)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    country = models.CharField(max_length=120, blank=True)
    country_code = models.CharField(max_length=2, blank=True, db_index=True)
    city = models.CharField(max_length=120, blank=True)
    kind = models.CharField(max_length=20, choices=Kind.choices, default=Kind.SCHOOL)
    start_text = models.CharField(max_length=120, blank=True)
    end_text = models.CharField(max_length=120, blank=True)
    start_year = models.PositiveSmallIntegerField(null=True, blank=True)
    end_year = models.PositiveSmallIntegerField(null=True, blank=True)
    summary = models.TextField(blank=True)
    description = models.TextField(blank=True)
    projects_summary = models.TextField(blank=True)
    status_note = models.CharField(
        max_length=255,
        blank=True,
        default="Manba holatiga ko'ra; 2026-yildagi amaldagi holat alohida tasdiqlanishi kerak.",
    )
    image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Xalqaro hamkor"
        verbose_name_plural = "Xalqaro hamkorlar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:280]
        if not self.original_name:
            self.original_name = self.name
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("partnerships:detail", args=[self.slug])

    @property
    def period_text(self):
        if self.start_text or self.end_text:
            return " – ".join(x for x in [self.start_text, self.end_text] if x) or "Manbada aniqlanmagan"
        if self.start_year and self.end_year:
            return f"{self.start_year}–{self.end_year}"
        if self.start_year:
            return f"{self.start_year}–"
        if self.end_year:
            return f"{self.end_year}-yilgacha"
        return "Manbada aniqlanmagan"


class InternationalProject(WorkflowModel):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    partner = models.ForeignKey(
        Partnership, null=True, blank=True, on_delete=models.SET_NULL, related_name="projects"
    )
    start_year = models.PositiveSmallIntegerField(null=True, blank=True)
    end_year = models.PositiveSmallIntegerField(null=True, blank=True)
    period_text = models.CharField(max_length=160, blank=True)
    summary = models.TextField(blank=True)
    description = models.TextField(blank=True)
    outcomes = models.TextField(blank=True)
    image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "-start_year", "title"]
        verbose_name = "Xalqaro loyiha"
        verbose_name_plural = "Xalqaro loyihalar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:280]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("partnerships:project_detail", args=[self.slug])
