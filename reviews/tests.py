from django.test import TestCase

from .forms import ReviewForm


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
