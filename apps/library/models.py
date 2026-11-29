from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import MediaAsset, WorkflowModel


class ArchiveDocument(WorkflowModel):
    class Category(models.TextChoices):
        ANNIVERSARY = "anniversary", "Yubiley nashri"
        MEMORY = "memory", "Ustoz xotiralari"
        HISTORY = "history", "Tarixiy ocherk"
        METHODICAL = "methodical", "Metodik material"
        PUBLICATION = "publication", "Nashr"
        OTHER = "other", "Boshqa"

    class Rights(models.TextChoices):
        UNKNOWN = "unknown", "Aniqlanmagan"
        SCHOOL_OWNED = "school_owned", "Maktabga tegishli"
        PERMISSION_GRANTED = "permission_granted", "Ruxsat olingan"
        EXCERPT_ONLY = "excerpt_only", "Faqat parcha"
        RESTRICTED = "restricted", "Cheklangan"

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    category = models.CharField(max_length=24, choices=Category.choices, default=Category.OTHER)
    author = models.CharField(max_length=220, blank=True)
    editor = models.CharField(max_length=220, blank=True)
    publication_year = models.PositiveSmallIntegerField(null=True, blank=True)
    year_text = models.CharField(max_length=100, blank=True)
    summary = models.TextField(blank=True)
    body = models.TextField(blank=True, help_text="Nashrga ruxsat berilgan matn yoki parcha.")
    cover = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    file = models.FileField(upload_to="public/library/%Y/", blank=True)
    rights_status = models.CharField(max_length=24, choices=Rights.choices, default=Rights.UNKNOWN)
    rights_note = models.TextField(blank=True)
    allow_download = models.BooleanField(default=False)
    pages = models.PositiveSmallIntegerField(null=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "-publication_year", "title"]
        verbose_name = "Arxiv nashri"
        verbose_name_plural = "Kutubxona va arxiv"

    def clean(self):
        super().clean()
        if self.file and not self.allow_download:
            raise ValidationError({"file": "Fayl biriktirilgan bo'lsa, yuklab olish ruxsatini belgilang."})
        if self.file and self.rights_status not in (self.Rights.SCHOOL_OWNED, self.Rights.PERMISSION_GRANTED):
            raise ValidationError({"file": "Fayl uchun mualliflik huquqi tasdiqlanishi shart."})

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:280]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("library:detail", args=[self.slug])
