from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import MasterProfile
from job_requests.models import JobRequest
from offers.models import Offer
from .forms import ReviewForm
from .models import Review


class ReviewFormTests(TestCase):

    def get_valid_data(self):
        return {
            "rating": "5",
            "comment": "Много добро качество на извършената работа.",
        }

    def test_form_is_valid_with_correct_data(self):
        form = ReviewForm(data=self.get_valid_data())

        self.assertTrue(form.is_valid(), form.errors)

    def test_custom_labels_and_help_texts(self):
        form = ReviewForm()

        self.assertEqual(form.fields["rating"].label, "Оценка")
        self.assertEqual(form.fields["comment"].label, "Твоят отзив")

        self.assertTrue(form.fields["rating"].help_text)
        self.assertTrue(form.fields["comment"].help_text)

    def test_rating_is_required(self):
        data = self.get_valid_data()
        data["rating"] = ""

        form = ReviewForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("rating", form.errors)

    def test_comment_is_required(self):
        data = self.get_valid_data()
        data["comment"] = ""

        form = ReviewForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("comment", form.errors)

    def test_rating_must_be_between_one_and_five(self):
        for rating in ("0", "6"):
            data = self.get_valid_data()
            data["rating"] = rating

            form = ReviewForm(data=data)

            self.assertFalse(form.is_valid())
            self.assertIn("rating", form.errors)

    def test_all_valid_ratings_are_accepted(self):
        for rating in ("1", "2", "3", "4", "5"):
            data = self.get_valid_data()
            data["rating"] = rating

            form = ReviewForm(data=data)

            self.assertTrue(form.is_valid(), form.errors)

    def test_comment_has_custom_placeholder(self):
        form = ReviewForm()

        self.assertEqual(
            form.fields["comment"].widget.attrs["placeholder"],
            "Сподели впечатленията си от работата на майстора...",
        )

    def test_comment_has_custom_required_error_message(self):
        data = self.get_valid_data()
        data["comment"] = ""

        form = ReviewForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["comment"][0],
            "Моля, напиши своя отзив.",
        )


class ReviewViewTestMixin:

    def setUp(self):
        User = get_user_model()

        self.client_user = User.objects.create_user(
            username="review_client",
            email="review_client@example.com",
            password="TestPassword123!",
            role="client",
        )

        self.other_client = User.objects.create_user(
            username="other_review_client",
            email="other_review_client@example.com",
            password="TestPassword123!",
            role="client",
        )

        self.master_user = User.objects.create_user(
            username="review_master",
            email="review_master@example.com",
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
            status=JobRequest.Status.COMPLETED,
        )

        self.offer = Offer.objects.create(
            job_request=self.job,
            master=self.master_profile,
            price="500.00",
            message="Ще извърша ремонта качествено.",
            estimated_days=5,
            status=Offer.Status.ACCEPTED,
        )

        self.review = Review.objects.create(
            offer=self.offer,
            rating=5,
            comment="Отлично свършена работа.",
        )

        self.other_job = JobRequest.objects.create(
            client=self.other_client,
            title="Ремонт на кухня",
            description="Ремонт на кухня.",
            city="Бургас",
            address="ул. Александровска 20",
            status=JobRequest.Status.COMPLETED,
        )

        self.other_offer = Offer.objects.create(
            job_request=self.other_job,
            master=self.master_profile,
            price="700.00",
            message="Предложение за ремонт.",
            estimated_days=7,
            status=Offer.Status.ACCEPTED,
        )

        self.other_review = Review.objects.create(
            offer=self.other_offer,
            rating=4,
            comment="Много добра работа.",
        )
        call_command("setup_groups")

    def get_valid_data(self):
        return {
            "rating": "4",
            "comment": "Актуализиран отзив за извършената работа.",
        }


class CreateReviewViewTests(ReviewViewTestMixin, TestCase):

    def setUp(self):
        super().setUp()

        self.second_job = JobRequest.objects.create(
            client=self.client_user,
            title="Ремонт на покрив",
            description="Ремонт на покрив на къща.",
            city="Бургас",
            address="ул. Примерна 5",
            status=JobRequest.Status.COMPLETED,
        )

        self.second_offer = Offer.objects.create(
            job_request=self.second_job,
            master=self.master_profile,
            price="900.00",
            message="Ще ремонтирам покрива.",
            estimated_days=8,
            status=Offer.Status.ACCEPTED,
        )

        self.url = reverse(
            "create_review",
            kwargs={"offer_id": self.second_offer.pk},
        )

    def test_client_can_open_create_review_form(self):
        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "reviews/create_review.html",
        )

    def test_client_can_create_review(self):
        self.client.force_login(self.client_user)

        response = self.client.post(
            self.url,
            data=self.get_valid_data(),
        )

        self.assertRedirects(
            response,
            reverse(
                "master_detail",
                kwargs={"pk": self.master_profile.pk},
            ),
        )

        review = Review.objects.get(offer=self.second_offer)
        self.assertEqual(review.rating, 4)
        self.assertEqual(
            review.comment,
            "Актуализиран отзив за извършената работа.",
        )

    def test_master_cannot_create_review(self):
        self.client.force_login(self.master_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

        self.assertFalse(
            Review.objects.filter(offer=self.second_offer).exists()
        )

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)

    def test_client_cannot_review_another_clients_offer(self):
        self.client.force_login(self.client_user)

        url = reverse(
            "create_review",
            kwargs={"offer_id": self.other_offer.pk},
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)


class UpdateReviewViewTests(ReviewViewTestMixin, TestCase):

    def setUp(self):
        super().setUp()

        self.url = reverse(
            "edit_review",
            kwargs={"pk": self.review.pk},
        )

    def test_client_can_open_own_review_for_editing(self):
        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "reviews/edit_review.html",
        )

    def test_client_can_edit_own_review(self):
        self.client.force_login(self.client_user)

        response = self.client.post(
            self.url,
            data=self.get_valid_data(),
        )

        self.assertRedirects(
            response,
            reverse(
                "master_detail",
                kwargs={"pk": self.master_profile.pk},
            ),
        )

        self.review.refresh_from_db()

        self.assertEqual(self.review.rating, 4)
        self.assertEqual(
            self.review.comment,
            "Актуализиран отзив за извършената работа.",
        )

    def test_client_cannot_edit_another_clients_review(self):
        self.client.force_login(self.other_client)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

    def test_master_cannot_edit_review(self):
        self.client.force_login(self.master_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)


class DeleteReviewViewTests(ReviewViewTestMixin, TestCase):

    def setUp(self):
        super().setUp()

        self.url = reverse(
            "delete_review",
            kwargs={"pk": self.review.pk},
        )

    def test_client_can_open_delete_confirmation(self):
        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "reviews/confirm_delete.html",
        )
        self.assertContains(response, "Сигурен ли си")

    def test_client_can_delete_own_review(self):
        self.client.force_login(self.client_user)

        response = self.client.post(self.url)

        self.assertRedirects(
            response,
            reverse(
                "master_detail",
                kwargs={"pk": self.master_profile.pk},
            ),
        )

        self.assertFalse(
            Review.objects.filter(pk=self.review.pk).exists()
        )

    def test_client_cannot_delete_another_clients_review(self):
        self.client.force_login(self.other_client)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 404)

        self.assertTrue(
            Review.objects.filter(pk=self.review.pk).exists()
        )

    def test_master_cannot_delete_review(self):
        self.client.force_login(self.master_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("home"))

        self.assertTrue(
            Review.objects.filter(pk=self.review.pk).exists()
        )

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)
