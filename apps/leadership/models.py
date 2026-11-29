from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import MediaAsset, WorkflowModel


class LeadershipProfile(WorkflowModel):
    class Role(models.TextChoices):
        DIRECTOR = "director", "Direktor"
        DEPUTY = "deputy", "Direktor o'rinbosari"
        ACTING = "acting", "Vazifasini bajaruvchi"

    full_name = models.CharField(max_length=200)
    original_name = models.CharField(max_length=200, blank=True, help_text="Manbadagi asl yozilish")
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    role = models.CharField(max_length=16, choices=Role.choices, default=Role.DIRECTOR)
    role_detail = models.CharField(max_length=160, blank=True)
    start_year = models.PositiveSmallIntegerField(null=True, blank=True)
    end_year = models.PositiveSmallIntegerField(null=True, blank=True)
    period_text = models.CharField(max_length=120, blank=True)
    biography = models.TextField(blank=True)
    contribution = models.TextField(blank=True)
    is_current = models.BooleanField(
        default=False,
        help_text="Faqat tasdiqlangan hozirgi rahbar uchun. Manbada oxirgi ko'rsatilgan shaxs avtomatik 'hozirgi' hisoblanmaydi.",
    )
    order = models.PositiveSmallIntegerField(default=0)
    image = models.ForeignKey(MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["order", "start_year", "full_name"]
        verbose_name = "Rahbar profili"
        verbose_name_plural = "Rahbariyat arxivi"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.full_name)[:220]
        if not self.original_name:
            self.original_name = self.full_name
        super().save(*args, **kwargs)

    def __str__(self):
        return self.full_name

    def get_absolute_url(self):
        return reverse("leadership:detail", args=[self.slug])

    @property
    def tenure(self):
        if self.period_text:
            return self.period_text
        if self.start_year and self.end_year:
            return f"{self.start_year}–{self.end_year}"
        if self.start_year:
            return f"{self.start_year}–"
        return "Manbada ko'rsatilmagan"
