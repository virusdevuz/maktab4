import uuid
from pathlib import Path

from django.conf import settings
from django.contrib.auth.signals import user_logged_out
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone


def avatar_upload_to(instance, filename):
    """A random filename keeps direct media URLs unguessable."""
    suffix = Path(filename).suffix.lower() or ".jpg"
    return f"avatars/{timezone.now():%Y/%m}/{uuid.uuid4().hex}{suffix}"


def describe_user_agent(user_agent):
    """Return a short, human-readable device label without storing extra data."""
    value = (user_agent or "").lower()
    browser = "Brauzer"
    if "edg/" in value:
        browser = "Edge"
    elif "chrome/" in value and "chromium/" not in value:
        browser = "Chrome"
    elif "firefox/" in value:
        browser = "Firefox"
    elif "safari/" in value and "chrome/" not in value:
        browser = "Safari"
    platform = "qurilma"
    if "iphone" in value or "ipad" in value:
        platform = "iOS"
    elif "android" in value:
        platform = "Android"
    elif "windows" in value:
        platform = "Windows"
    elif "mac os" in value or "macintosh" in value:
        platform = "macOS"
    elif "linux" in value:
        platform = "Linux"
    return f"{browser} · {platform}"


class UserSession(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tracked_sessions",
    )
    session_key = models.CharField(max_length=64, unique=True)
    user_agent = models.CharField(max_length=300, blank=True)
    ip_hash = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        ordering = ["-last_seen"]
        verbose_name = "Faol qurilma"
        verbose_name_plural = "Faol qurilmalar"

    @property
    def device(self):
        return describe_user_agent(self.user_agent)

    def __str__(self):
        return f"{self.user} · {self.device}"


class UserProfile(models.Model):
    class Gender(models.TextChoices):
        MALE = "male", "Erkak"
        FEMALE = "female", "Ayol"
        OTHER = "other", "Boshqa"
        UNSPECIFIED = "unspecified", "Ko‘rsatilmagan"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField(max_length=200, blank=True)
    role_note = models.CharField(max_length=200, blank=True)
    birth_year = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="Tug‘ilgan yili",
    )
    gender = models.CharField(
        max_length=16,
        choices=Gender.choices,
        default=Gender.UNSPECIFIED,
        verbose_name="Jinsi",
    )
    bio = models.TextField(blank=True, verbose_name="O‘zi haqida")
    avatar = models.ImageField(
        upload_to=avatar_upload_to,
        blank=True,
        verbose_name="Avatar",
    )
    address = models.CharField(max_length=300, blank=True, verbose_name="Yashash manzili")
    profession = models.CharField(max_length=200, blank=True, verbose_name="Kasbi")
    must_change_password = models.BooleanField(default=False)
    last_seen_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Foydalanuvchi profili"
        verbose_name_plural = "Foydalanuvchi profillari"

    def __str__(self):
        return self.user.get_full_name() or self.display_name or self.user.get_username()


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def ensure_user_profile(sender, instance, created, **kwargs):
    """Every new account gets an editable profile immediately."""
    if created:
        UserProfile.objects.get_or_create(user=instance)


@receiver(user_logged_out)
def remove_logged_out_session(sender, request, user, **kwargs):
    if request is not None and request.session.session_key:
        UserSession.objects.filter(session_key=request.session.session_key).delete()
