from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import MasterProfile
from job_requests.models import JobRequest
from offers.models import Offer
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


class JobRequestDeleteViewTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.client_user = User.objects.create_user(
            username="delete_client",
            email="delete_client@example.com",
            password="TestPassword123!",
            role="client",
        )

        self.other_client = User.objects.create_user(
            username="other_client",
            email="other_client@example.com",
            password="TestPassword123!",
            role="client",
        )

        self.job = JobRequest.objects.create(
            client=self.client_user,
            title="Ремонт на баня",
            description="Основен ремонт",
            city="Бургас",
            address="ул. Александровска 10",
        )

        self.url = reverse(
            "delete_job",
            kwargs={"pk": self.job.pk},
        )

    def test_master_cannot_delete_job(self):
        master = get_user_model().objects.create_user(
            username="delete_master",
            email="delete_master@example.com",
            password="TestPassword123!",
            role="master",
        )

        self.client.force_login(master)

        response = self.client.post(self.url, follow=False)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("my_jobs"))

        self.assertTrue(
            JobRequest.objects.filter(pk=self.job.pk).exists()
        )

    def test_client_can_open_delete_confirmation(self):
        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "requests/confirm_delete.html",
        )

    def test_client_can_delete_own_open_job(self):
        self.client.force_login(self.client_user)

        response = self.client.post(self.url)

        self.assertRedirects(
            response,
            reverse("my_jobs"),
        )
        self.assertFalse(
            JobRequest.objects.filter(pk=self.job.pk).exists()
        )

    def test_client_cannot_delete_another_clients_job(self):
        self.client.force_login(self.other_client)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            JobRequest.objects.filter(pk=self.job.pk).exists()
        )

    def test_client_cannot_delete_job_in_progress(self):
        self.job.status = JobRequest.Status.IN_PROGRESS
        self.job.save()

        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            JobRequest.objects.filter(pk=self.job.pk).exists()
        )

    def test_client_cannot_delete_job_with_accepted_offer(self):
        master_user = get_user_model().objects.create_user(
            username="delete_master",
            email="delete_master@example.com",
            password="TestPassword123!",
            role="master",
        )

        master_profile = MasterProfile.objects.create(
            user=master_user,
            description="Опитен майстор",
            experience_years=5,
            city="Бургас",
        )

        Offer.objects.create(
            job_request=self.job,
            master=master_profile,
            price="500.00",
            message="Ще извърша ремонта.",
            estimated_days=5,
            status=Offer.Status.ACCEPTED,
        )

        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            JobRequest.objects.filter(pk=self.job.pk).exists()
        )

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)


class JobRequestUpdateViewTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.client_user = User.objects.create_user(
            username="edit_client",
            email="edit_client@example.com",
            password="TestPassword123!",
            role="client",
        )

        self.other_client = User.objects.create_user(
            username="other_edit_client",
            email="other_edit_client@example.com",
            password="TestPassword123!",
            role="client",
        )

        self.master = User.objects.create_user(
            username="edit_master",
            email="edit_master@example.com",
            password="TestPassword123!",
            role="master",
        )

        self.category = ServiceCategory.objects.create(
            name="Ремонт"
        )

        self.service = Service.objects.create(
            name="Ремонт на баня",
            category=self.category,
        )

        self.job = JobRequest.objects.create(
            client=self.client_user,
            title="Стара заявка",
            description="Старо описание",
            city="Бургас",
            address="Стар адрес",
        )

        self.job.services.add(self.service)

        self.url = reverse(
            "edit_job",
            kwargs={"pk": self.job.pk},
        )

    def get_valid_data(self):
        return {
            "title": "Редактирана заявка",
            "description": "Ново описание на ремонта.",
            "city": "София",
            "address": "бул. България 10",
            "budget_min": "300.00",
            "budget_max": "1200.00",
            "services": [self.service.pk],
            "deadline": "",
        }

    def test_client_can_open_edit_page(self):
        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "requests/edit_job.html",
        )

    def test_client_can_edit_own_open_job(self):
        self.client.force_login(self.client_user)

        response = self.client.post(
            self.url,
            data=self.get_valid_data(),
        )

        self.assertRedirects(
            response,
            reverse("my_jobs"),
        )

        self.job.refresh_from_db()

        self.assertEqual(
            self.job.title,
            "Редактирана заявка",
        )
        self.assertEqual(self.job.city, "София")

    def test_client_cannot_edit_another_clients_job(self):
        self.client.force_login(self.other_client)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

        self.job.refresh_from_db()
        self.assertEqual(self.job.title, "Стара заявка")

    def test_client_cannot_edit_job_in_progress(self):
        self.job.status = JobRequest.Status.IN_PROGRESS
        self.job.save()

        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_master_cannot_edit_job(self):
        self.client.force_login(self.master)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("my_jobs"))

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)

    def test_client_cannot_edit_job_with_accepted_offer(self):
        master_profile = MasterProfile.objects.create(
            user=self.master,
            description="Опитен майстор",
            experience_years=5,
            city="Бургас",
        )

        Offer.objects.create(
            job_request=self.job,
            master=master_profile,
            price="500.00",
            message="Ще извърша ремонта.",
            estimated_days=5,
            status=Offer.Status.ACCEPTED,
        )

        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)