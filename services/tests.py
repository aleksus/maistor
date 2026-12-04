
from django.test import TestCase
from django.urls import reverse

from .models import Service, ServiceCategory


class ServiceViewsTests(TestCase):
    def setUp(self):
        self.category = ServiceCategory.objects.create(
            name="Тестова категория",
            description="Описание на категорията",
        )

        self.service = Service.objects.create(
            category=self.category,
            name="Тестова услуга",
            description="Описание на услугата",
        )

    def test_category_list_displays_categories(self):
        response = self.client.get(reverse("category_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.category.name)
        self.assertIn(
            self.category,
            response.context["categories"],
        )

    def test_service_list_displays_only_services_from_selected_category(self):
        another_category = ServiceCategory.objects.create(
            name="Друга тестова категория",
        )
        another_service = Service.objects.create(
            category=another_category,
            name="Друга тестова услуга",
        )

        response = self.client.get(
            reverse("service_list", args=[self.category.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.service.name)
        self.assertNotContains(response, another_service.name)
        self.assertEqual(
            list(response.context["services"]),
            [self.service],
        )
        self.assertEqual(
            response.context["category"],
            self.category,
        )

    def test_service_list_returns_404_for_missing_category(self):
        response = self.client.get(
            reverse("service_list", args=[999999])
        )

        self.assertEqual(response.status_code, 404)
