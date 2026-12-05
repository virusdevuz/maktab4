"""Privacy-friendly aggregate analytics. No IP addresses or user tracking."""
from django.db import models


class PageViewCounter(models.Model):
    path = models.CharField(max_length=500)
    day = models.DateField(db_index=True)
    count = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("path", "day")]
        ordering = ["-day", "-count"]
        verbose_name = "Sahifa ko'rishlari"
        verbose_name_plural = "Sahifa ko'rishlari"

    def __str__(self):
        return f"{self.path} {self.day}: {self.count}"


class PageViewReferrer(models.Model):
    """Aggregate external referrer host only. No URL, IP or user identity."""

    host = models.CharField(max_length=255)
    day = models.DateField(db_index=True)
    count = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = [("host", "day")]
        ordering = ["-day", "-count"]
        verbose_name = "Tashqi manba"
        verbose_name_plural = "Tashqi manbalar"

    def __str__(self):
        return f"{self.host} {self.day}: {self.count}"


class SearchQueryLog(models.Model):
    query = models.CharField(max_length=300)
    language = models.CharField(max_length=8, default="uz")
    results_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Qidiruv so'rovi"
        verbose_name_plural = "Qidiruv so'rovlari"

    def __str__(self):
        return self.query
