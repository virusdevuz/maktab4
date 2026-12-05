from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.news.models import NewsCategory


User = get_user_model()


class CategoryHubTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="category-hub-admin",
            email="category-hub-admin@example.com",
            password="StrongPass-123!",
            is_staff=True,
        )

    def test_staff_can_open_central_category_hub(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse("dashboard:categories"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "E&#x27;lon toifalari")
        self.assertContains(response, "Yangilik toifalari")
        self.assertContains(response, "Yutuq toifalari")
        self.assertContains(response, "Tizim toifalari")

    def test_staff_can_create_and_edit_news_category_from_hub(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            reverse("dashboard:category_create", args=["news"]),
            {"name": "Maktab yangiliklari", "order": "1"},
        )
        self.assertRedirects(
            response,
            reverse("dashboard:category_list", args=["news"]),
        )
        category = NewsCategory.objects.get(name="Maktab yangiliklari")

        response = self.client.post(
            reverse("dashboard:category_edit", args=["news", category.pk]),
            {"name": "Maktab xabarlari", "order": "0"},
        )
        self.assertRedirects(
            response,
            reverse("dashboard:category_list", args=["news"]),
        )
        category.refresh_from_db()
        self.assertEqual(category.name, "Maktab xabarlari")

        response = self.client.post(
            reverse("dashboard:category_delete", args=["news", category.pk])
        )
        self.assertRedirects(
            response,
            reverse("dashboard:category_list", args=["news"]),
        )
        self.assertFalse(NewsCategory.objects.filter(pk=category.pk).exists())

    def test_regular_user_cannot_open_category_hub(self):
        member = User.objects.create_user(
            username="category-hub-member",
            email="category-hub-member@example.com",
            password="StrongPass-123!",
        )
        self.client.force_login(member)

        response = self.client.get(reverse("dashboard:categories"), follow=True)

        self.assertRedirects(response, reverse("core:home"))
