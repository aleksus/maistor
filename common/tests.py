from decimal import Decimal

from django.template import Context, Template
from django.test import SimpleTestCase


class EuroFilterTests(SimpleTestCase):
    def test_formats_decimal_as_euro(self):
        template = Template(
            '{% load project_tags %}{{ value|euro }}'
        )
        result = template.render(
            Context({"value": Decimal("1234.50")})
        )

        self.assertEqual(result, "1 234,50 €")

    def test_formats_zero(self):
        template = Template(
            '{% load project_tags %}{{ value|euro }}'
        )
        result = template.render(Context({"value": Decimal("0")}))

        self.assertEqual(result, "0,00 €")

    def test_handles_missing_value(self):
        template = Template(
            '{% load project_tags %}{{ value|euro }}'
        )
        result = template.render(Context({"value": None}))

        self.assertEqual(result, "—")


class BudgetRangeTagTests(SimpleTestCase):
    def render_budget(self, minimum, maximum):
        template = Template(
            '{% load project_tags %}'
            '{% budget_range minimum maximum %}'
        )
        return template.render(
            Context({
                "minimum": minimum,
                "maximum": maximum,
            })
        )

    def test_formats_complete_budget_range(self):
        result = self.render_budget(
            Decimal("100"),
            Decimal("500"),
        )

        self.assertEqual(result, "От 100,00 € до 500,00 €")

    def test_formats_minimum_only(self):
        result = self.render_budget(Decimal("100"), None)

        self.assertEqual(result, "От 100,00 €")

    def test_formats_maximum_only(self):
        result = self.render_budget(None, Decimal("500"))

        self.assertEqual(result, "До 500,00 €")

    def test_handles_missing_budget(self):
        result = self.render_budget(None, None)

        self.assertEqual(result, "Не е посочен")


class ShowMessagesTagTests(SimpleTestCase):
    def render_messages(self, messages):
        template = Template(
            '{% load project_tags %}'
            '{% show_messages messages %}'
        )
        return template.render(Context({"messages": messages}))

    def test_renders_success_message(self):
        result = self.render_messages([
            {"tags": "success", "message": "Успешно записване"}
        ])

        self.assertIn("alert-success", result)
        self.assertIn("Успешно записване", result)

    def test_renders_error_message(self):
        result = self.render_messages([
            {"tags": "error", "message": "Възникна грешка"}
        ])

        self.assertIn("alert-danger", result)
        self.assertIn("Възникна грешка", result)

    def test_renders_multiple_messages(self):
        result = self.render_messages([
            {"tags": "success", "message": "Успех"},
            {"tags": "warning", "message": "Внимание"},
        ])

        self.assertIn("Успех", result)
        self.assertIn("Внимание", result)

    def test_renders_nothing_when_no_messages(self):
        result = self.render_messages([])

        self.assertNotIn("alert-success", result)
        self.assertNotIn("alert-danger", result)
