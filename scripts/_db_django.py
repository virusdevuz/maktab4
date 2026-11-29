import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

import django

django.setup()

from django.db import connection

print("configured", connection.settings_dict.get("ENGINE"), connection.settings_dict.get("HOST"))
with connection.cursor() as cursor:
    cursor.execute("select 1")
    print("result", cursor.fetchone())
