import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

import django

django.setup()

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from apps.source_import.models import ImageReview

settings.ALLOWED_HOSTS = list(settings.ALLOWED_HOSTS) + ["testserver"]

User = get_user_model()
user, _ = User.objects.get_or_create(
    username="_smoke_staff",
    defaults={"is_staff": True, "is_superuser": True},
)
user.is_staff = True
user.is_superuser = True
user.set_password("smoke-test-password-123")
user.save()

client = Client()
client.force_login(user)

pages = [
    "dashboard:home",
    "dashboard:content",
    "dashboard:review",
    "dashboard:media",
    "dashboard:sources",
    "dashboard:analytics",
    "dashboard:messages",
    "dashboard:audit",
    "dashboard:profile",
]
for name in pages:
    url = reverse(name)
    response = client.get(url)
    print(f"{'OK' if response.status_code == 200 else 'FAIL'} {response.status_code} {url}")

# Content filters
for query in ["?model=teachers", "?model=history-events", "?model=achievements"]:
    response = client.get(reverse("dashboard:content") + query)
    print(f"{'OK' if response.status_code == 200 else 'FAIL'} {response.status_code} {query}")

# Real private image (an existing director portrait)
real = ImageReview.objects.exclude(candidate_file="").first()
if real:
    response = client.get(reverse("dashboard:private_image", args=[real.pk]))
    print(
        "PRIVATE IMAGE",
        response.status_code,
        response.headers.get("Content-Type"),
        real.candidate_file,
    )
else:
    print("NO IMAGE REVIEW")

# Traversal guard
temp = ImageReview.objects.create(
    candidate_file="../originals/secret.txt",
    sha256="a" * 64,
)
response = client.get(reverse("dashboard:private_image", args=[temp.pk]))
print("TRAVERSAL", response.status_code)
temp.delete()

client.logout()
user.delete()
print("TEMP USER DELETED")
