from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import MediaAsset, WorkflowModel


class TeacherProfile(WorkflowModel):
    class Status(models.TextChoices):
        CURRENT = "current", "Hozirgi"
        FORMER = "former", "Sobiq"
        HONORARY = "honorary", "Faxriy"
        HISTORICAL = "historical", "Tarixiy"
        UNKNOWN = "unknown", "Manbada aniqlanmagan"

    full_name = models.CharField(max_length=200)
    original_name = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    teacher_status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.UNKNOWN,
        db_index=True,
        help_text="Ustozning maktabdagi holati. Nashr holati alohida `status` maydonida.",
    )
    subject = models.ForeignKey(
        "school.Subject", null=True, blank=True, on_delete=models.SET_NULL, related_name="teachers"
    )
    position = models.CharField(max_length=180, blank=True)
    years_text = models.CharField(max_length=120, blank=True)
    biography = models.TextField(blank=True)
    contribution = models.TextField(blank=True)
    memorial = models.BooleanField(default=False)
    image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "full_name"]
        indexes = [
            models.Index(fields=["teacher_status", "full_name"], name="teachers_tstatus_name_idx")
        ]
        verbose_name = "Ustoz profili"
        verbose_name_plural = "Ustozlar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.full_name)[:220]
        if not self.original_name:
            self.original_name = self.full_name
        super().save(*args, **kwargs)

    def __str__(self):
        return self.full_name

    def get_absolute_url(self):
        return reverse("teachers:detail", args=[self.slug])
