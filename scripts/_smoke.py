import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

import django

django.setup()

from django.conf import settings
from django.test import Client
from django.urls import reverse

settings.ALLOWED_HOSTS = list(settings.ALLOWED_HOSTS) + ["testserver"]

from apps.achievements.models import Achievement
from apps.events.models import Event
from apps.gallery.models import GalleryAlbum
from apps.history.models import HistoricalEvent, HistoricalPeriod
from apps.leadership.models import LeadershipProfile
from apps.library.models import ArchiveDocument
from apps.partnerships.models import InternationalProject, Partnership
from apps.school.models import EducationalDirection
from apps.teachers.models import TeacherProfile

client = Client()

urls = [
    ("core:home", None),
    ("core:privacy", None),
    ("core:accessibility", None),
    ("core:site_map", None),
    ("school:index", None),
    ("school:education", None),
    ("school:facts", None),
    ("history:index", None),
    ("history:timeline", None),
    ("leadership:index", None),
    ("teachers:index", None),
    ("achievements:index", None),
    ("partnerships:index", None),
    ("partnerships:projects", None),
    ("news:index", None),
    ("news:archive", None),
    ("events:index", None),
    ("events:archive", None),
    ("gallery:index", None),
    ("gallery:photos", None),
    ("library:index", None),
    ("contact:index", None),
    ("search:results", None),
    ("sitemap", None),
]

for name, args in urls:
    try:
        url = reverse(name) if args is None else reverse(name, args=args)
    except Exception as exc:
        print("REVERSE-FAIL", name, exc)
        continue
    response = client.get(url)
    marker = "OK" if response.status_code == 200 else "FAIL"
    print(f"{marker:4} {response.status_code} {url}")

object_urls = [
    ("school:direction_detail", EducationalDirection.objects.public().first()),
    ("history:period_detail", HistoricalPeriod.objects.public().first()),
    ("history:event_detail", HistoricalEvent.objects.public().first()),
    ("leadership:detail", LeadershipProfile.objects.public().first()),
    ("teachers:detail", TeacherProfile.objects.public().first()),
    ("achievements:detail", Achievement.objects.public().first()),
    ("partnerships:detail", Partnership.objects.public().first()),
    ("partnerships:project_detail", InternationalProject.objects.public().first()),
    ("events:detail", Event.objects.public().filter(is_historical=True).first()),
    ("gallery:album_detail", GalleryAlbum.objects.public().first()),
    ("library:detail", ArchiveDocument.objects.public().first()),
]
for name, obj in object_urls:
    if obj is None:
        print("NO-OBJECT", name)
        continue
    url = obj.get_absolute_url()
    response = client.get(url)
    marker = "OK" if response.status_code == 200 else "FAIL"
    print(f"{marker:4} {response.status_code} {url}")

home = client.get("/")
print("HOME hero:", "img_0040" in home.content.decode("utf-8"))
print("HOME 150+:", "150+" in home.content.decode("utf-8"))

teachers = client.get("/ustozlar/")
print("TEACHERS Shtelli:", "Shtelli" in teachers.content.decode("utf-8"))

achievements = client.get("/yutuqlar/")
text = achievements.content.decode("utf-8")
for private_name in ["Usmonov Abdunosir", "Karimova Sabrina", "Xudaykulov Mirfayz"]:
    print("PRIVATE NAME LEAK", private_name, private_name in text)

for path in ("/bitiruvchilar/", "/hujjatlar/", "/manbalar/"):
    print("REMOVED PAGE", path, client.get(path).status_code)

search = client.get("/qidiruv/?q=Shtelli")
print("SEARCH:", search.status_code, "Shtelli" in search.content.decode("utf-8"))

lang = client.post("/i18n/setlang/", {"language": "ru", "next": "/"})
print("SETLANG:", lang.status_code, lang.cookies.get("django_language"))

admin = client.get("/admin/")
print("ADMIN anonymous:", admin.status_code, admin.url if hasattr(admin, "url") else "")

dash = client.get("/dashboard/")
print("DASHBOARD anonymous:", dash.status_code, dash.url if hasattr(dash, "url") else "")

robots = client.get("/robots.txt")
print("ROBOTS:", robots.status_code, robots["Content-Type"])

print("404:", client.get("/bu-sahifa-yoq/").status_code)
