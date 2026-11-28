from django import forms
from .models import JobRequest


class JobRequestForm(forms.ModelForm):

    class Meta:
        model = JobRequest
        fields = [
            "title",
            "description",
            "city",
            "address",
            "budget_min",
            "budget_max",
            "services",
            "deadline",
        ]

        labels = {
            "title": "Заглавие на заявката",
            "description": "Описание на необходимата работа",
            "city": "Град",
            "address": "Адрес на обекта",
            "budget_min": "Минимален бюджет (лв.)",
            "budget_max": "Максимален бюджет (лв.)",
            "services": "Видове услуги",
            "deadline": "Желан краен срок",
        }

        help_texts = {
            "title": "Въведи кратко и ясно заглавие на заявката.",
            "description": "Опиши подробно работата, която трябва да бъде извършена.",
            "city": "Посочи града, в който се намира обектът.",
            "address": "Адресът е незадължителен.",
            "budget_min": "Минималната сума, която предвиждаш.",
            "budget_max": "Максималната сума, която предвиждаш.",
            "services": "Можеш да избереш повече от една услуга.",
            "deadline": "Полето не е задължително.",
        }

        error_messages = {
            "title": {
                "required": "Моля, въведи заглавие на заявката.",
                "max_length": "Заглавието не може да надвишава 200 символа.",
            },
            "description": {
                "required": "Моля, опиши необходимата работа.",
            },
            "city": {
                "required": "Моля, въведи град.",
                "max_length": "Името на града не може да надвишава 100 символа.",
            },
            "address": {
                "max_length": "Адресът не може да надвишава 255 символа.",
            },
        }

        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "Например: Ремонт на баня"
            }),
            "description": forms.Textarea(attrs={
                "rows": 5,
                "placeholder": "Опиши подробно каква работа трябва да се извърши..."
            }),
            "city": forms.TextInput(attrs={
                "placeholder": "Например: Бургас"
            }),
            "address": forms.TextInput(attrs={
                "placeholder": "Например: ул. Александровска 10"
            }),
            "budget_min": forms.NumberInput(attrs={
                "min": "0",
                "step": "0.01",
                "placeholder": "Например: 200"
            }),
            "budget_max": forms.NumberInput(attrs={
                "min": "0",
                "step": "0.01",
                "placeholder": "Например: 1000"
            }),
            "services": forms.CheckboxSelectMultiple(),
            "deadline": forms.DateInput(attrs={
                "type": "date"
            }),
        }

    def clean(self):
        cleaned_data = super().clean()

        budget_min = cleaned_data.get("budget_min")
        budget_max = cleaned_data.get("budget_max")

        if (
            budget_min is not None
            and budget_max is not None
            and budget_min > budget_max
        ):
            raise forms.ValidationError(
                "Минималният бюджет не може да бъде по-голям от максималния."
            )

        return cleaned_data