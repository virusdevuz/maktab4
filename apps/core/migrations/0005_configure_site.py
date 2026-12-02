from urllib.parse import urlparse

from django.conf import settings
from django.db import migrations


def configure_site(apps, schema_editor):
    """Keep django.contrib.sites in sync with the configured public URL."""
    Site = apps.get_model("sites", "Site")
    parsed = urlparse(settings.SITE_URL)
    domain = parsed.netloc or "4-school.uz"
    Site.objects.update_or_create(
        pk=settings.SITE_ID,
        defaults={"domain": domain, "name": "4-maktab"},
    )


class Migration(migrations.Migration):
    dependencies = [
        ("sites", "0002_alter_domain_unique"),
        ("core", "0004_databasefile"),
    ]

    operations = [
        migrations.RunPython(configure_site, migrations.RunPython.noop),
    ]
