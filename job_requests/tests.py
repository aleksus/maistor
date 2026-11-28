
from decimal import Decimal

from django.test import TestCase

from services.models import Service, ServiceCategory
from .forms import JobRequestForm


class JobRequestFormTests(TestCase):

    def setUp(self):
        self.category = ServiceCategory.objects.create(
            name="Ремонт"
        )
        self.service = Service.objects.create(
            name="Ремонт на баня",
            category=self.category,
        )

    def get_valid_data(self):
        return {
            "title": "Ремонт на баня",
            "description": "Необходим е основен ремонт на банята.",
            "city": "Бургас",
            "address": "ул. Александровска 10",
            "budget_min": "200.00",
            "budget_max": "1000.00",
            "services": [self.service.pk],
            "deadline": "",
        }

    def test_form_is_valid_with_correct_data(self):
        form = JobRequestForm(data=self.get_valid_data())

        self.assertTrue(form.is_valid(), form.errors)

    def test_title_and_help_texts_are_customized(self):
        form = JobRequestForm()

        self.assertEqual(
            form.fields["title"].label,
            "Заглавие на заявката",
        )
        self.assertTrue(form.fields["title"].help_text)

    def test_title_is_required(self):
        data = self.get_valid_data()
        data["title"] = ""

        form = JobRequestForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)

    def test_city_is_required(self):
        data = self.get_valid_data()
        data["city"] = ""

        form = JobRequestForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("city", form.errors)

    def test_title_max_length_validation(self):
        data = self.get_valid_data()
        data["title"] = "А" * 201

        form = JobRequestForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)

    def test_city_max_length_validation(self):
        data = self.get_valid_data()
        data["city"] = "А" * 101

        form = JobRequestForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("city", form.errors)

    def test_minimum_budget_cannot_exceed_maximum(self):
        data = self.get_valid_data()
        data["budget_min"] = "1500.00"
        data["budget_max"] = "1000.00"

        form = JobRequestForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)

    def test_equal_budgets_are_valid(self):
        data = self.get_valid_data()
        data["budget_min"] = "500.00"
        data["budget_max"] = "500.00"

        form = JobRequestForm(data=data)

        self.assertTrue(form.is_valid(), form.errors)
