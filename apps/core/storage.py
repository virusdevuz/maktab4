"""Database-backed file storage for admin-uploaded media.

Files are stored as ``bytea`` in PostgreSQL (Neon), which keeps a deployment
self-contained: only the database connection is needed for images, avatars and
PDF/DOCX documents. Static assets still live in ``static/``.
"""
from __future__ import annotations

import mimetypes
import os
from io import BytesIO

from django.core.files.base import File
from django.core.files.storage import Storage
from django.urls import reverse
from django.utils.deconstruct import deconstructible

from .models import DatabaseFile


@deconstructible
class DatabaseStorage(Storage):
    def _open(self, name, mode="rb"):
        try:
            obj = DatabaseFile.objects.get(name=name)
        except DatabaseFile.DoesNotExist as exc:
            raise FileNotFoundError(name) from exc
        return File(BytesIO(bytes(obj.content)), name=name)

    def _save(self, name, content):
        name = self.get_available_name(name)
        content.seek(0)
        data = content.read()
        content_type = mimetypes.guess_type(name)[0] or "application/octet-stream"
        DatabaseFile.objects.update_or_create(
            name=name,
            defaults={
                "content": data,
                "content_type": content_type,
                "size": len(data),
            },
        )
        return name

    def exists(self, name):
        return DatabaseFile.objects.filter(name=name).exists()

    def delete(self, name):
        DatabaseFile.objects.filter(name=name).delete()

    def size(self, name):
        return DatabaseFile.objects.get(name=name).size

    def url(self, name):
        name = name.replace("\\", "/")
        return reverse("core:db_media", kwargs={"name": name})

    def get_available_name(self, name, max_length=None):
        name = name.replace("\\", "/")
        if max_length and len(name) > max_length:
            base, extension = os.path.splitext(name)
            name = base[: max_length - len(extension)] + extension
        if not self.exists(name):
            return name
        base, extension = os.path.splitext(name)
        index = 1
        while self.exists(f"{base}_{index}{extension}"):
            index += 1
        return f"{base}_{index}{extension}"
