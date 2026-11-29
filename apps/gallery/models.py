from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import MediaAsset, WorkflowModel


class GalleryAlbum(WorkflowModel):
    class Category(models.TextChoices):
        ARCHITECTURE = "architecture", "Maktab binosi"
        HISTORICAL = "historical", "Tarixiy fotoarxiv"
        SCHOOL_LIFE = "school_life", "Maktab hayoti"
        INTERNATIONAL = "international", "Xalqaro hamkorlik"
        ACHIEVEMENTS = "achievements", "Yutuqlar"
        ANNIVERSARY = "anniversary", "Yubiley"
        OTHER = "other", "Boshqa"

    title = models.CharField(max_length=220)
    slug = models.SlugField(max_length=240, unique=True, blank=True)
    category = models.CharField(max_length=24, choices=Category.choices, default=Category.OTHER)
    year = models.PositiveSmallIntegerField(null=True, blank=True, db_index=True)
    year_text = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    cover = models.ForeignKey(
        MediaAsset, null=True, blank=True, on_delete=models.SET_NULL, related_name="album_covers"
    )
    order = models.PositiveSmallIntegerField(default=0)
    is_featured = models.BooleanField(default=False)

    class Meta:
        ordering = ["order", "-year", "title"]
        verbose_name = "Galereya albomi"
        verbose_name_plural = "Galereya albomlari"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)[:240]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("gallery:album_detail", args=[self.slug])

    def public_images(self):
        return self.images.filter(
            asset__is_public=True,
            asset__review_status="approved",
            asset__publication_approval="approved",
        ).select_related("asset").order_by("order", "id")


class GalleryImage(models.Model):
    album = models.ForeignKey(GalleryAlbum, on_delete=models.CASCADE, related_name="images")
    asset = models.ForeignKey(MediaAsset, on_delete=models.PROTECT, related_name="gallery_uses")
    caption = models.TextField(blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "Galereya surati"
        verbose_name_plural = "Galereya suratlari"

    def __str__(self):
        return self.caption[:80] or self.asset.original_filename
