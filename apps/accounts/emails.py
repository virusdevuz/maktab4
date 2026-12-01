"""Branded, multipart password-reset email helpers.

The reset email contains the school logo as an inline ``cid:`` image so it
renders even when the site is running on a local address that Gmail cannot
reach.  The image and the HTML alternative are wrapped in
``multipart/related`` (inside the HTML part) which is what mail clients expect
for embedded images.
"""
import email
from email.message import EmailMessage, MIMEPart
from pathlib import Path

from django.conf import settings
from django.core.mail import EmailMultiAlternatives

LOGO_CID = "4maktab-logo"


class BrandedEmailMultiAlternatives(EmailMultiAlternatives):
    """Turn Django's ``multipart/mixed`` attachment layout into related.

    Django's default layout for an HTML email with an attachment is
    ``multipart/mixed``: ``alternative(text, html)`` plus the image.  Most
    clients resolve ``cid:`` images there too, but ``multipart/related`` is the
    standards-compliant structure and is handled consistently by Gmail, Apple
    Mail and Outlook.  This subclass keeps Django's API and only rewrites the
    final MIME tree.
    """

    def message(self, *, policy=email.policy.default):
        message = super().message(policy=policy)
        if not self.attachments:
            return message
        if message.get_content_subtype() != "mixed":
            return message

        related = EmailMessage(policy=policy)
        for name, value in message.items():
            if not name.lower().startswith("content-"):
                related[name] = value
        related.make_related()
        related.set_param("type", "multipart/alternative")
        for part in message.iter_parts():
            related.attach(part)
        return related


def email_logo_attachment():
    """Return the site logo as an inline MIME part, or ``None`` if missing."""
    path = Path(settings.BASE_DIR) / "static" / "img" / "site-logo.jpg"
    try:
        logo_bytes = path.read_bytes()
    except OSError:
        return None

    part = MIMEPart(policy=email.policy.default)
    part.set_content(
        logo_bytes,
        maintype="image",
        subtype="jpeg",
        disposition="inline",
        filename="4-maktab-logotipi.jpg",
        cid=f"<{LOGO_CID}>",
    )
    return part
