from django import forms

from .models import Review


class ReviewForm(forms.ModelForm):
    comment = forms.CharField(
        required=True,
        label="Твоят отзив",
        help_text="Опиши впечатленията си от качеството на работата.",
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 5,
            "placeholder": "Сподели впечатленията си от работата на майстора..."
        }),
        error_messages={
            "required": "Моля, напиши своя отзив.",
        },
    )

    class Meta:
        model = Review
        fields = ["rating", "comment"]

        labels = {
            "rating": "Оценка",
            "comment": "Твоят отзив",
        }

        help_texts = {
            "rating": "Избери оценка от 1 до 5 звезди.",
            "comment": "Опиши впечатленията си от качеството на работата.",
        }

        error_messages = {
            "rating": {
                "required": "Моля, избери оценка.",
                "invalid_choice": "Моля, избери оценка между 1 и 5.",
            },
            "comment": {
                "required": "Моля, напиши своя отзив.",
            },
        }

        widgets = {
            "rating": forms.Select(
                choices=[
                    (5, "★★★★★ - Отлично"),
                    (4, "★★★★ - Много добро"),
                    (3, "★★★ - Добро"),
                    (2, "★★ - Незадоволително"),
                    (1, "★ - Лошо"),
                ],
                attrs={"class": "form-select"}
            ),
            "comment": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Сподели впечатленията си от работата на майстора..."
            }),
        }

    def clean_rating(self):
        rating = self.cleaned_data["rating"]

        if rating < 1 or rating > 5:
            raise forms.ValidationError(
                "Оценката трябва да бъде между 1 и 5."
            )

        return rating
