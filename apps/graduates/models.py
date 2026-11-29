from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import MediaAsset, WorkflowModel


class GraduateProfile(WorkflowModel):
    full_name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    graduation_year = models.PositiveSmallIntegerField(null=True, blank=True)
    graduation_text = models.CharField(max_length=120, blank=True)
    profession = models.CharField(max_length=200, blank=True)
    workplace = models.CharField(max_length=200, blank=True)
    biography = models.TextField(blank=True)
    is_featured = models.BooleanField(default=False)
    image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "-graduation_year", "full_name"]
        verbose_name = "Bitiruvchi profili"
        verbose_name_plural = "Bitiruvchilar"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.full_name)[:220]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.full_name

    def get_absolute_url(self):
        return reverse("admin:graduates_graduateprofile_change", args=[self.pk])
