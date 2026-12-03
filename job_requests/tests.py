from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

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

    def test_form_fields_have_placeholders(self):
        form = JobRequestForm()

        self.assertEqual(
            form.fields["title"].widget.attrs["placeholder"],
            "Например: Ремонт на баня",
        )
        self.assertEqual(
            form.fields["description"].widget.attrs["placeholder"],
            "Опиши подробно каква работа трябва да се извърши...",
        )
        self.assertEqual(
            form.fields["city"].widget.attrs["placeholder"],
            "Например: Бургас",
        )
        self.assertEqual(
            form.fields["budget_min"].widget.attrs["placeholder"],
            "Например: 200",
        )

    def test_budget_validation_has_custom_error_message(self):
        data = self.get_valid_data()
        data["budget_min"] = "1500.00"
        data["budget_max"] = "1000.00"

        form = JobRequestForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["__all__"][0],
            "Минималният бюджет не може да бъде по-голям от максималния.",
        )

    def test_required_title_has_custom_error_message(self):
        data = self.get_valid_data()
        data["title"] = ""

        form = JobRequestForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["title"][0],
            "Моля, въведи заглавие на заявката.",
        )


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
        call_command("setup_groups")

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
        call_command("setup_groups")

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


class AvailableRequestsViewTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.master = User.objects.create_user(
            username="available_master",
            email="available_master@example.com",
            password="TestPassword123!",
            role="master",
        )

        self.client_user = User.objects.create_user(
            username="available_client",
            email="available_client@example.com",
            password="TestPassword123!",
            role="client",
        )

        self.category = ServiceCategory.objects.create(
            name="Ремонт",
        )

        self.bathroom_service = Service.objects.create(
            name="Ремонт на баня",
            category=self.category,
        )

        self.painting_service = Service.objects.create(
            name="Боядисване",
            category=self.category,
        )

        self.job_bathroom = JobRequest.objects.create(
            client=self.client_user,
            title="Ремонт на баня",
            description="Основен ремонт на баня.",
            city="Бургас",
            address="ул. Александровска 10",
            budget_min=200,
            budget_max=1000,
        )

        self.job_painting = JobRequest.objects.create(
            client=self.client_user,
            title="Боядисване на апартамент",
            description="Боядисване на две стаи.",
            city="София",
            address="бул. България 10",
            budget_min=100,
            budget_max=300,
        )

        self.job_kitchen = JobRequest.objects.create(
            client=self.client_user,
            title="Ремонт на кухня",
            description="Ремонт на кухненско помещение.",
            city="Бургас",
            address="ул. Морска 5",
            budget_min=300,
            budget_max=600,
        )

        self.job_bathroom.services.add(self.bathroom_service)
        self.job_painting.services.add(self.painting_service)
        self.job_kitchen.services.add(self.painting_service)

        now = timezone.now()

        JobRequest.objects.filter(
            pk=self.job_bathroom.pk
        ).update(created_at=now - timedelta(days=3))

        JobRequest.objects.filter(
            pk=self.job_painting.pk
        ).update(created_at=now - timedelta(days=2))

        JobRequest.objects.filter(
            pk=self.job_kitchen.pk
        ).update(created_at=now - timedelta(days=1))

        self.url = reverse("available_requests")

        call_command("setup_groups")

        self.client.force_login(self.master)

    def get_result_ids(self, response):
        return list(
            response.context["requests"].values_list("id", flat=True)
        )

    def test_master_can_view_available_requests(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "requests/available_requests.html",
        )

        self.assertEqual(
            len(response.context["requests"]),
            3,
        )

    def test_search_filters_requests_by_title(self):
        response = self.client.get(
            self.url,
            {"search": "баня"},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.get_result_ids(response),
            [self.job_bathroom.pk],
        )

    def test_city_filter_works(self):
        response = self.client.get(
            self.url,
            {"city": "Бургас"},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            set(self.get_result_ids(response)),
            {
                self.job_bathroom.pk,
                self.job_kitchen.pk,
            },
        )

    def test_service_filter_works(self):
        response = self.client.get(
            self.url,
            {"service": str(self.bathroom_service.pk)},
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.get_result_ids(response),
            [self.job_bathroom.pk],
        )

    def test_multiple_filters_work_together(self):
        response = self.client.get(
            self.url,
            {
                "city": "Бургас",
                "service": str(self.painting_service.pk),
            },
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            self.get_result_ids(response),
            [self.job_kitchen.pk],
        )

    def test_requests_are_sorted_newest_first_by_default(self):
        response = self.client.get(self.url)

        self.assertEqual(
            self.get_result_ids(response),
            [
                self.job_kitchen.pk,
                self.job_painting.pk,
                self.job_bathroom.pk,
            ],
        )

    def test_requests_can_be_sorted_oldest_first(self):
        response = self.client.get(
            self.url,
            {"sort": "oldest"},
        )

        self.assertEqual(
            self.get_result_ids(response),
            [
                self.job_bathroom.pk,
                self.job_painting.pk,
                self.job_kitchen.pk,
            ],
        )

    def test_requests_can_be_sorted_by_lowest_budget(self):
        response = self.client.get(
            self.url,
            {"sort": "budget_low"},
        )

        self.assertEqual(
            self.get_result_ids(response),
            [
                self.job_painting.pk,
                self.job_kitchen.pk,
                self.job_bathroom.pk,
            ],
        )

    def test_requests_can_be_sorted_by_highest_budget(self):
        response = self.client.get(
            self.url,
            {"sort": "budget_high"},
        )

        self.assertEqual(
            self.get_result_ids(response),
            [
                self.job_bathroom.pk,
                self.job_kitchen.pk,
                self.job_painting.pk,
            ],
        )

    def test_client_cannot_view_available_requests(self):
        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

    def test_anonymous_user_is_redirected_to_login(self):
        self.client.logout()

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)


class RequestDetailViewTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.master = User.objects.create_user(
            username="detail_master",
            email="detail_master@example.com",
            password="TestPassword123!",
            role="master",
        )

        self.client_user = User.objects.create_user(
            username="detail_client",
            email="detail_client@example.com",
            password="TestPassword123!",
            role="client",
        )

        self.job = JobRequest.objects.create(
            client=self.client_user,
            title="Ремонт на баня",
            description="Основен ремонт на баня.",
            city="Бургас",
            address="ул. Александровска 10",
        )

        self.url = reverse(
            "request_detail",
            kwargs={"pk": self.job.pk},
        )

        call_command("setup_groups")

    def test_master_can_view_open_request(self):
        self.client.force_login(self.master)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "requests/request_detail.html",
        )

    def test_client_cannot_view_request_details(self):
        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)

    def test_master_cannot_view_closed_request(self):
        self.job.status = JobRequest.Status.COMPLETED
        self.job.save()

        self.client.force_login(self.master)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)


class ClientRequestIntegrationTests(TestCase):
    def test_new_client_can_register_and_publish_request_with_services(self):
        # Подготвяме групите и permissions както при deployment.
        call_command("setup_groups")

        # Регистрация на нов клиент.
        registration_response = self.client.post(
            reverse("register"),
            {
                "username": "integration_client",
                "email": "integration@example.com",
                "phone": "0888123456",
                "role": "client",
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            },
        )

        self.assertRedirects(
            registration_response,
            reverse("client_profile_setup"),
        )

        user = get_user_model().objects.get(
            username="integration_client"
        )

        # Проверяваме групата и правото за публикуване.
        self.assertTrue(
            user.groups.filter(name="Клиенти").exists()
        )
        self.assertTrue(
            user.has_perm("requests.add_jobrequest")
        )

        # Проверяваме, че началните услуги са заредени.
        service = Service.objects.select_related(
            "category"
        ).first()

        self.assertIsNotNone(service)

        # Отваряме формата за нова заявка.
        form_response = self.client.get(
            reverse("create_job")
        )

        self.assertEqual(form_response.status_code, 200)
        self.assertContains(
            form_response,
            service.name,
        )

        # Публикуваме заявка с избрана услуга.
        request_response = self.client.post(
            reverse("create_job"),
            {
                "title": "Интеграционен тест",
                "description": "Проверка на публикуването.",
                "city": "Бургас",
                "address": "ул. Тестова 1",
                "budget_min": "200.00",
                "budget_max": "500.00",
                "services": [service.pk],
                "deadline": "",
            },
        )

        self.assertRedirects(
            request_response,
            reverse("my_jobs"),
        )

        job = JobRequest.objects.get(
            title="Интеграционен тест"
        )

        self.assertEqual(job.client, user)
        self.assertIn(service, job.services.all())
