from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import TestCase
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import MasterProfile
from job_requests.models import JobRequest
from .forms import OfferForm
from .models import Offer
from .tasks import send_new_offer_notification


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

    def test_form_fields_have_placeholders(self):
        form = OfferForm()

        self.assertEqual(
            form.fields["price"].widget.attrs["placeholder"],
            "Например: 250",
        )
        self.assertEqual(
            form.fields["message"].widget.attrs["placeholder"],
            "Опиши как ще изпълниш работата...",
        )
        self.assertEqual(
            form.fields["estimated_days"].widget.attrs["placeholder"],
            "Например: 3",
        )

    def test_zero_price_has_custom_error_message(self):
        data = self.get_valid_data()
        data["price"] = "0"

        form = OfferForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["price"][0],
            "Цената трябва да бъде по-голяма от 0.",
        )

    def test_zero_estimated_days_has_custom_error_message(self):
        data = self.get_valid_data()
        data["estimated_days"] = "0"

        form = OfferForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["estimated_days"][0],
            "Срокът трябва да бъде поне 1 ден.",
        )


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
        call_command("setup_groups")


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


class MasterOffersFilterTests(OfferViewTestMixin, TestCase):

    def create_offer(self, title, price, status=Offer.Status.PENDING):
        job = JobRequest.objects.create(
            client=self.client_user,
            title=title,
            description="Описание на заявката.",
            city="Бургас",
            address="ул. Александровска 10",
        )

        return Offer.objects.create(
            job_request=job,
            master=self.master_profile,
            price=price,
            message="Предложение за изпълнение.",
            estimated_days=5,
            status=status,
        )

    def get_offers(self, params=None):
        self.client.force_login(self.master_user)

        response = self.client.get(
            reverse("master_offers"),
            params or {},
        )

        self.assertEqual(response.status_code, 200)
        return list(response.context["offers"])

    def test_search_filters_by_job_title(self):
        self.create_offer("Ремонт на покрив", "800.00")

        offers = self.get_offers({"search": "покрив"})

        self.assertEqual(len(offers), 1)
        self.assertEqual(
            offers[0].job_request.title,
            "Ремонт на покрив",
        )

    def test_status_filter_shows_only_selected_status(self):
        self.create_offer(
            "Боядисване на стая",
            "300.00",
            Offer.Status.ACCEPTED,
        )
        self.create_offer(
            "Монтаж на врата",
            "200.00",
            Offer.Status.REJECTED,
        )

        offers = self.get_offers({
            "status": Offer.Status.ACCEPTED,
        })

        self.assertEqual(len(offers), 1)
        self.assertEqual(
            offers[0].status,
            Offer.Status.ACCEPTED,
        )

    def test_search_and_status_filters_work_together(self):
        self.create_offer(
            "Ремонт на покрив",
            "800.00",
            Offer.Status.ACCEPTED,
        )
        self.create_offer(
            "Ремонт на покрив",
            "700.00",
            Offer.Status.REJECTED,
        )

        offers = self.get_offers({
            "search": "покрив",
            "status": Offer.Status.ACCEPTED,
        })

        self.assertEqual(len(offers), 1)
        self.assertEqual(
            offers[0].status,
            Offer.Status.ACCEPTED,
        )

    def test_sort_by_price_ascending(self):
        expensive = self.create_offer(
            "Скъп ремонт",
            "900.00",
        )
        cheap = self.create_offer(
            "Евтин ремонт",
            "200.00",
        )

        offers = self.get_offers({"sort": "price_low"})

        self.assertEqual(offers[0].pk, cheap.pk)
        self.assertEqual(offers[-1].pk, expensive.pk)

    def test_sort_by_price_descending(self):
        expensive = self.create_offer(
            "Скъп ремонт",
            "900.00",
        )
        cheap = self.create_offer(
            "Евтин ремонт",
            "200.00",
        )

        offers = self.get_offers({"sort": "price_high"})

        self.assertEqual(offers[0].pk, expensive.pk)
        self.assertEqual(offers[-1].pk, cheap.pk)

    def test_sort_by_newest_first(self):
        older = self.create_offer(
            "По-стара оферта",
            "400.00",
        )
        newer = self.create_offer(
            "По-нова оферта",
            "600.00",
        )

        old_date = timezone.now() - timedelta(days=2)
        new_date = timezone.now()

        Offer.objects.filter(pk=older.pk).update(
            created_at=old_date,
        )
        Offer.objects.filter(pk=newer.pk).update(
            created_at=new_date,
        )

        offers = self.get_offers({"sort": "newest"})

        self.assertEqual(offers[0].pk, newer.pk)

    def test_sort_by_oldest_first(self):
        older = self.create_offer(
            "По-стара оферта",
            "400.00",
        )
        newer = self.create_offer(
            "По-нова оферта",
            "600.00",
        )

        old_date = timezone.now() - timedelta(days=2)
        new_date = timezone.now()

        Offer.objects.filter(pk=older.pk).update(
            created_at=old_date,
        )
        Offer.objects.filter(pk=newer.pk).update(
            created_at=new_date,
        )

        offers = self.get_offers({"sort": "oldest"})

        self.assertEqual(offers[0].pk, older.pk)


class OfferPermissionViewTests(OfferViewTestMixin, TestCase):

    def test_master_can_open_create_offer_form(self):
        self.client.force_login(self.master_user)

        response = self.client.get(
            reverse(
                "create_offer",
                kwargs={"request_id": self.job.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "offers/create_offer.html",
        )

    def test_client_cannot_open_create_offer_form(self):
        self.client.force_login(self.client_user)

        response = self.client.get(
            reverse(
                "create_offer",
                kwargs={"request_id": self.job.pk},
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

    def test_anonymous_user_cannot_open_create_offer_form(self):
        response = self.client.get(
            reverse(
                "create_offer",
                kwargs={"request_id": self.job.pk},
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)

    def test_client_can_view_offers_for_own_request(self):
        self.client.force_login(self.client_user)

        response = self.client.get(
            reverse(
                "request_offers",
                kwargs={"request_id": self.job.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "offers/request_offers.html",
        )

    def test_master_cannot_view_request_offers(self):
        self.client.force_login(self.master_user)

        response = self.client.get(
            reverse(
                "request_offers",
                kwargs={"request_id": self.job.pk},
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

    def test_anonymous_user_cannot_view_request_offers(self):
        response = self.client.get(
            reverse(
                "request_offers",
                kwargs={"request_id": self.job.pk},
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)

    def test_client_can_accept_pending_offer(self):
        self.client.force_login(self.client_user)

        response = self.client.post(
            reverse(
                "accept_offer",
                kwargs={"offer_id": self.offer.pk},
            )
        )

        self.assertRedirects(
            response,
            reverse(
                "request_offers",
                kwargs={"request_id": self.job.pk},
            ),
        )

        self.offer.refresh_from_db()
        self.job.refresh_from_db()

        self.assertEqual(
            self.offer.status,
            Offer.Status.ACCEPTED,
        )
        self.assertEqual(
            self.job.status,
            JobRequest.Status.IN_PROGRESS,
        )

    def test_master_cannot_accept_offer(self):
        self.client.force_login(self.master_user)

        response = self.client.post(
            reverse(
                "accept_offer",
                kwargs={"offer_id": self.offer.pk},
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

        self.offer.refresh_from_db()
        self.assertEqual(
            self.offer.status,
            Offer.Status.PENDING,
        )

    def test_anonymous_user_cannot_accept_offer(self):
        response = self.client.post(
            reverse(
                "accept_offer",
                kwargs={"offer_id": self.offer.pk},
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)

    def test_master_can_view_own_orders(self):
        self.offer.status = Offer.Status.ACCEPTED
        self.offer.save()

        self.client.force_login(self.master_user)

        response = self.client.get(
            reverse("master_orders")
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "offers/master_orders.html",
        )

    def test_client_cannot_view_master_orders(self):
        self.client.force_login(self.client_user)

        response = self.client.get(
            reverse("master_orders")
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

    def test_anonymous_user_cannot_view_master_orders(self):
        response = self.client.get(
            reverse("master_orders")
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)

    def test_master_can_complete_own_order(self):
        self.offer.status = Offer.Status.ACCEPTED
        self.offer.save()

        self.job.status = JobRequest.Status.IN_PROGRESS
        self.job.save()

        self.client.force_login(self.master_user)

        response = self.client.post(
            reverse(
                "complete_order",
                kwargs={"request_id": self.job.pk},
            )
        )

        self.assertRedirects(
            response,
            reverse("master_orders"),
        )

        self.job.refresh_from_db()
        self.assertEqual(
            self.job.status,
            JobRequest.Status.COMPLETED,
        )

    def test_client_cannot_complete_order(self):
        self.client.force_login(self.client_user)

        response = self.client.post(
            reverse(
                "complete_order",
                kwargs={"request_id": self.job.pk},
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

        self.job.refresh_from_db()
        self.assertEqual(
            self.job.status,
            JobRequest.Status.OPEN,
        )

    def test_anonymous_user_cannot_complete_order(self):
        response = self.client.post(
            reverse(
                "complete_order",
                kwargs={"request_id": self.job.pk},
            )
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)


class DeleteOfferViewTests(OfferViewTestMixin, TestCase):

    def setUp(self):
        super().setUp()
        self.url = reverse(
            "delete_offer",
            kwargs={"pk": self.offer.pk},
        )

    def test_master_can_open_delete_confirmation(self):
        self.client.force_login(self.master_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "offers/confirm_delete.html",
        )
        self.assertContains(response, self.job.title)

    def test_master_can_delete_own_pending_offer(self):
        self.client.force_login(self.master_user)

        response = self.client.post(self.url)

        self.assertRedirects(
            response,
            reverse("master_offers"),
        )
        self.assertFalse(
            Offer.objects.filter(pk=self.offer.pk).exists()
        )

    def test_master_cannot_delete_another_masters_offer(self):
        self.client.force_login(self.other_master_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            Offer.objects.filter(pk=self.offer.pk).exists()
        )

    def test_master_cannot_delete_accepted_offer(self):
        self.offer.status = Offer.Status.ACCEPTED
        self.offer.save()

        self.client.force_login(self.master_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            Offer.objects.filter(pk=self.offer.pk).exists()
        )

    def test_master_cannot_delete_rejected_offer(self):
        self.offer.status = Offer.Status.REJECTED
        self.offer.save()

        self.client.force_login(self.master_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_client_cannot_delete_offer(self):
        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

        self.assertTrue(
            Offer.objects.filter(pk=self.offer.pk).exists()
        )

    def test_anonymous_user_cannot_delete_offer(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="noreply@majstor.bg",
)
class SendNewOfferNotificationTests(OfferViewTestMixin, TestCase):

    def test_notification_is_sent_successfully(self):
        result = send_new_offer_notification.run(self.offer.pk)

        self.assertEqual(len(mail.outbox), 1)

        sent_email = mail.outbox[0]

        self.assertEqual(
            sent_email.subject,
            "Получихте нова оферта в Majstor.bg",
        )
        self.assertEqual(
            sent_email.to,
            [self.client_user.email],
        )
        self.assertIn(self.job.title, sent_email.body)
        self.assertIn("500.00 €", sent_email.body)
        self.assertIn("5 дни", sent_email.body)

        self.assertEqual(
            result,
            f"Известие изпратено до {self.client_user.email}.",
        )

    def test_notification_is_not_sent_without_client_email(self):
        self.client_user.email = ""
        self.client_user.save(update_fields=["email"])

        result = send_new_offer_notification.run(self.offer.pk)

        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(
            result,
            "Клиентът няма посочен имейл адрес.",
        )

    def test_missing_offer_does_not_send_notification(self):
        result = send_new_offer_notification.run(999999)

        self.assertEqual(len(mail.outbox), 0)
        self.assertEqual(
            result,
            "Офертата не е намерена.",
        )
