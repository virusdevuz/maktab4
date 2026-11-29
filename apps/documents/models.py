from django.core.validators import FileExtensionValidator
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import WorkflowModel


class PublicDocument(WorkflowModel):
    class Category(models.TextChoices):
        CHARTER = "charter", "Nizom"
        POLICY = "policy", "Siyosat"
        REPORT = "report", "Hisobot"
        ORDER = "order", "Buyruq"
        OTHER = "other", "Boshqa"

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    description = models.TextField(blank=True)
    file = models.FileField(
        upload_to="public/documents/%Y/",
        blank=True,
        validators=[FileExtensionValidator(["pdf", "docx", "xlsx", "txt"])],
    )
    issued_date = models.DateField(null=True, blank=True)
    document_number = models.CharField(max_length=120, blank=True)
    allow_download = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "-issued_date", "title"]
        verbose_name = "Ommaviy hujjat"
        verbose_name_plural = "Ommaviy hujjatlar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:280]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("admin:documents_publicdocument_change", args=[self.pk])
