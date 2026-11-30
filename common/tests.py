from decimal import Decimal

from django.test import SimpleTestCase
from django.template import Context, Template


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