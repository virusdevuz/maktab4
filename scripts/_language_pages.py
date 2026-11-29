import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

import django

django.setup()

from bs4 import BeautifulSoup
from django.conf import settings
from django.test import Client

settings.ALLOWED_HOSTS = list(settings.ALLOWED_HOSTS) + ["testserver"]
client = Client()

for path in ["/maktab/", "/maktab/talim/", "/tarix/", "/ustozlar/", "/yutuqlar/"]:
    response = client.get(path, HTTP_ACCEPT_LANGUAGE="ru")
    soup = BeautifulSoup(response.content, "html.parser")
    for tag in soup(["script", "style", "svg"]):
        tag.decompose()
    text = " ".join(soup.get_text(" ").split())
    print(f"===== {path} {response.status_code} =====")
    print(text[500:1800])
    print()
