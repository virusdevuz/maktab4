from io import BytesIO

from PIL import Image
from django.core.files.base import ContentFile
from django.test import TestCase
from django.urls import reverse

from apps.core.models import DatabaseFile
from apps.core.storage import DatabaseStorage


class DatabaseStorageTests(TestCase):
    def test_roundtrip_uses_database(self):
        storage = DatabaseStorage()
        name = storage.save("public/test/storage.txt", ContentFile(b"salom"))

        self.assertEqual(name, "public/test/storage.txt")
        self.assertTrue(storage.exists(name))
        self.assertEqual(storage.size(name), 5)
        with storage.open(name) as handle:
            self.assertEqual(handle.read(), b"salom")
        self.assertEqual(storage.url(name), reverse("core:db_media", args=[name]))

        storage.delete(name)
        self.assertFalse(storage.exists(name))

    def test_db_media_serves_public_files(self):
        DatabaseFile.objects.create(
            name="public/test/media.txt",
            content=b"public-content",
            content_type="text/plain",
            size=14,
        )
        response = self.client.get(reverse("core:db_media", args=["public/test/media.txt"]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), b"public-content")

    def test_db_media_resizes_public_images_to_webp(self):
        buffer = BytesIO()
        Image.new("RGB", (1600, 900), "teal").save(buffer, format="PNG")
        DatabaseFile.objects.create(
            name="public/test/photo.png",
            content=buffer.getvalue(),
            content_type="image/png",
            size=len(buffer.getvalue()),
        )

        response = self.client.get(
            reverse("core:db_media", args=["public/test/photo.png"]),
            {"w": "320", "fmt": "webp"},
        )
        content = b"".join(response.streaming_content)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/webp")
        self.assertIn("immutable", response["Cache-Control"])
        self.assertEqual(Image.open(BytesIO(content)).size, (320, 180))
        self.assertTrue(
            DatabaseFile.objects.filter(name="public/test/photo.w320.webp").exists()
        )

    def test_db_media_hides_private_paths(self):
        DatabaseFile.objects.create(
            name="avatars/test/avatar.txt",
            content=b"private-content",
            content_type="text/plain",
            size=15,
        )
        response = self.client.get(reverse("core:db_media", args=["avatars/test/avatar.txt"]))

        self.assertEqual(response.status_code, 404)
