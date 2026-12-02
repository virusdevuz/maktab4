"""Keep django.contrib.sites aligned with the public SITE_URL setting."""
from urllib.parse import urlparse

from django.conf import settings
from django.db import OperationalError, ProgrammingError
from django.db.models.signals import post_migrate
from django.dispatch import receiver


@receiver(post_migrate)
def configure_site_from_settings(sender, app_config, using, **kwargs):
    if app_config is None or app_config.name != "apps.core":
        return
    from django.contrib.sites.models import Site

    domain = urlparse(settings.SITE_URL).netloc or "4-school.uz"
    try:
        Site.objects.using(using).update_or_create(
            pk=settings.SITE_ID,
            defaults={"domain": domain, "name": "4-maktab"},
        )
    except (OperationalError, ProgrammingError):
        # The sites table may not exist during a partial/initial migration.
        return
