from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import MasterProfile
from job_requests.models import JobRequest
from .forms import OfferForm
from .models import Offer


class OfferFormTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.client_user = User.objects.create_user(
            username="form_client",
            email="form_client@example.com",
            password="TestPassword123!",
            role="client",
        )

        self.master_user = User.objects.create_user(
            username="form_master",
            email="form_master@example.com",
            password="TestPassword123!",
            role="master",
        )

        self.master_profile = MasterProfile.objects.create(
            user=self.master_user,
            description="Опитен майстор",
            experience_years=5,
            city="Бургас",
        )

        self.job = JobRequest.objects.create(
            client=self.client_user,
            title="Ремонт на баня",
            description="Основен ремонт на баня.",
            city="Бургас",
            address="ул. Александровска 10",
        )

    def get_valid_data(self):
        return {
            "price": "500.00",
            "message": "Ще извърша ремонта качествено.",
            "estimated_days": "5",
        }

    def test_valid_data(self):
        form = OfferForm(data=self.get_valid_data())

        self.assertTrue(form.is_valid(), form.errors)

    def test_custom_labels_and_help_texts(self):
        form = OfferForm()

        self.assertEqual(
            form.fields["price"].label,
            "Предложена цена (€)",
        )
        self.assertEqual(
            form.fields["message"].label,
            "Съобщение до клиента",
        )
        self.assertEqual(
            form.fields["estimated_days"].label,
            "Очакван срок (дни)",
        )

        self.assertTrue(form.fields["price"].help_text)
        self.assertTrue(form.fields["message"].help_text)
        self.assertTrue(form.fields["estimated_days"].help_text)

    def test_price_is_required(self):
        data = self.get_valid_data()
        data["price"] = ""

        form = OfferForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("price", form.errors)

    def test_message_is_required(self):
        data = self.get_valid_data()
        data["message"] = ""

        form = OfferForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("message", form.errors)

    def test_estimated_days_is_required(self):
        data = self.get_valid_data()
        data["estimated_days"] = ""

        form = OfferForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("estimated_days", form.errors)

    def test_zero_price_is_invalid(self):
        data = self.get_valid_data()
        data["price"] = "0"

        form = OfferForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("price", form.errors)

    def test_negative_price_is_invalid(self):
        data = self.get_valid_data()
        data["price"] = "-10"

        form = OfferForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("price", form.errors)

    def test_zero_estimated_days_is_invalid(self):
        data = self.get_valid_data()
        data["estimated_days"] = "0"

        form = OfferForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("estimated_days", form.errors)

    def test_negative_estimated_days_is_invalid(self):
        data = self.get_valid_data()
        data["estimated_days"] = "-3"

        form = OfferForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("estimated_days", form.errors)


class OfferViewTestMixin:

    def setUp(self):
        User = get_user_model()

        self.master_user = User.objects.create_user(
            username="offers_master",
            email="offers_master@example.com",
            password="TestPassword123!",
            role="master",
        )

        self.other_master_user = User.objects.create_user(
            username="other_offers_master",
            email="other_offers_master@example.com",
            password="TestPassword123!",
            role="master",
        )

        self.client_user = User.objects.create_user(
            username="offers_client",
            email="offers_client@example.com",
            password="TestPassword123!",
            role="client",
        )

        self.master_profile = MasterProfile.objects.create(
            user=self.master_user,
            description="Опитен майстор",
            experience_years=5,
            city="Бургас",
        )

        self.other_master_profile = MasterProfile.objects.create(
            user=self.other_master_user,
            description="Друг майстор",
            experience_years=3,
            city="София",
        )

        self.job = JobRequest.objects.create(
            client=self.client_user,
            title="Ремонт на баня",
            description="Основен ремонт.",
            city="Бургас",
            address="ул. Александровска 10",
        )

        self.offer = Offer.objects.create(
            job_request=self.job,
            master=self.master_profile,
            price="500.00",
            message="Ще извърша ремонта.",
            estimated_days=5,
        )


class MasterOffersViewTests(OfferViewTestMixin, TestCase):

    def test_master_can_view_own_offers(self):
        self.client.force_login(self.master_user)

        response = self.client.get(
            reverse("master_offers")
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "offers/master_offers.html",
        )
        self.assertContains(response, "Ремонт на баня")
        self.assertContains(response, "Редактирай офертата")

    def test_master_cannot_see_other_masters_offers(self):
        other_job = JobRequest.objects.create(
            client=self.client_user,
            title="Боядисване",
            description="Боядисване на стая.",
            city="София",
            address="ул. Витоша 5",
        )

        Offer.objects.create(
            job_request=other_job,
            master=self.other_master_profile,
            price="300.00",
            message="Ще боядисам стаята.",
            estimated_days=2,
        )

        self.client.force_login(self.master_user)

        response = self.client.get(
            reverse("master_offers")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Ремонт на баня")
        self.assertNotContains(response, "Боядисване")

    def test_client_cannot_view_master_offers(self):
        self.client.force_login(self.client_user)

        response = self.client.get(
            reverse("master_offers")
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(
            reverse("master_offers")
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)


class UpdateOfferViewTests(OfferViewTestMixin, TestCase):

    def setUp(self):
        super().setUp()

        self.url = reverse(
            "edit_offer",
            kwargs={"pk": self.offer.pk},
        )

    def get_valid_data(self):
        return {
            "price": "650.00",
            "message": "Актуализирано предложение за ремонта.",
            "estimated_days": "7",
        }

    def test_master_can_open_own_pending_offer(self):
        self.client.force_login(self.master_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "offers/edit_offer.html",
        )

    def test_master_can_edit_own_pending_offer(self):
        self.client.force_login(self.master_user)

        response = self.client.post(
            self.url,
            data=self.get_valid_data(),
        )

        self.assertRedirects(
            response,
            reverse("master_offers"),
        )

        self.offer.refresh_from_db()

        self.assertEqual(self.offer.price, 650)
        self.assertEqual(
            self.offer.message,
            "Актуализирано предложение за ремонта.",
        )
        self.assertEqual(self.offer.estimated_days, 7)
        self.assertEqual(
            self.offer.status,
            Offer.Status.PENDING,
        )

    def test_master_cannot_edit_another_masters_offer(self):
        self.client.force_login(self.other_master_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_master_cannot_edit_accepted_offer(self):
        self.offer.status = Offer.Status.ACCEPTED
        self.offer.save()

        self.client.force_login(self.master_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_master_cannot_edit_rejected_offer(self):
        self.offer.status = Offer.Status.REJECTED
        self.offer.save()

        self.client.force_login(self.master_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_client_cannot_edit_offer(self):
        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)
