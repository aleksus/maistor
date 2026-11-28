from django.test import TestCase

from .forms import OfferForm


class OfferFormTests(TestCase):

    def get_valid_data(self):
        return {
            "price": "250.00",
            "message": "Ще извърша ремонта качествено и в уговорения срок.",
            "estimated_days": "3",
        }

    def test_form_is_valid_with_correct_data(self):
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

        for field in ("price", "message", "estimated_days"):
            self.assertTrue(form.fields[field].help_text)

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
        data["estimated_days"] = "-2"

        form = OfferForm(data=data)

        self.assertFalse(form.is_valid())
        self.assertIn("estimated_days", form.errors)
