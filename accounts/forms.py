from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.forms import UserCreationForm

from .models import User, MasterProfile, ClientProfile


class UserRegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "phone",
            "role",
            "password1",
            "password2",
        ]
        labels = {
            "username": "Потребителско име",
            "email": "Имейл адрес",
            "phone": "Телефон",
            "role": "Регистрирам се като",
        }
        help_texts = {
            "username": "Избери уникално потребителско име.",
            "email": "Използвай валиден имейл адрес.",
            "phone": "Въведи телефон за връзка.",
            "role": "Избери дали си клиент или майстор.",
        }
        error_messages = {
            "username": {
                "required": "Потребителското име е задължително.",
                "unique": "Това потребителско име вече е заето.",
            },
            "email": {
                "required": "Имейл адресът е задължителен.",
                "invalid": "Въведи валиден имейл адрес.",
                "unique": "Този имейл адрес вече е регистриран.",
            },
            "phone": {
                "max_length": "Телефонът не може да надвишава 20 символа.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["username"].widget.attrs.update({
            "placeholder": "Например: ivan123",
        })
        self.fields["email"].widget.attrs.update({
            "placeholder": "Например: ivan@example.com",
        })
        self.fields["phone"].widget.attrs.update({
            "placeholder": "Например: 0888123456",
        })
        self.fields["role"].empty_label = "Избери роля"
        self.fields["password1"].label = "Парола"
        self.fields["password1"].help_text = (
            "Използвай поне 8 символа и избягвай лесни за отгатване пароли."
        )
        self.fields["password1"].widget.attrs.update({
            "placeholder": "Въведи парола",
        })
        self.fields["password2"].label = "Потвърди паролата"
        self.fields["password2"].help_text = (
            "Въведи повторно същата парола."
        )
        self.fields["password2"].widget.attrs.update({
            "placeholder": "Повтори паролата",
        })

    def clean_role(self):
        role = self.cleaned_data["role"]

        if role not in [User.Role.CLIENT, User.Role.MASTER]:
            raise forms.ValidationError(
                "Невалидна потребителска роля."
            )

        return role


class MasterProfileForm(forms.ModelForm):
    username = forms.CharField(
        label="Потребителско име",
        disabled=True,
        required=False,
    )
    email = forms.EmailField(
        label="Имейл адрес",
        disabled=True,
        required=False,
    )

    class Meta:
        model = MasterProfile
        fields = [
            "description",
            "experience_years",
            "city",
            "address",
            "price_from",
            "services",
        ]
        labels = {
            "description": "Описание на услугите",
            "experience_years": "Години опит",
            "city": "Град",
            "address": "Адрес",
            "price_from": "Начална цена (€)",
            "services": "Предлагани услуги",
        }
        help_texts = {
            "description": "Опишете опита си и услугите, които предлагате.",
            "experience_years": "Посочете броя години професионален опит.",
            "price_from": "Посочете минималната цена за услугите си.",
            "services": "Изберете услугите, които предлагате.",
        }
        error_messages = {
            "description": {
                "required": "Описанието е задължително.",
            },
            "experience_years": {
                "required": "Посочете годините си опит.",
                "invalid": "Въведете валиден брой години.",
                "min_value": "Годините опит не могат да бъдат отрицателни.",
            },
            "city": {
                "required": "Градът е задължителен.",
                "max_length": "Името на града не може да надвишава 100 символа.",
            },
            "address": {
                "max_length": "Адресът не може да надвишава 255 символа.",
            },
            "price_from": {
                "invalid": "Въведете валидна цена.",
                "max_digits": "Цената съдържа прекалено много цифри.",
                "max_decimal_places": "Цената може да има най-много два знака след десетичната запетая.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.pk:
            self.fields["username"].initial = self.instance.user.username
            self.fields["email"].initial = self.instance.user.email

        self.fields["description"].widget.attrs.update({
            "placeholder": "Опишете своя опит и предлаганите услуги...",
            "rows": 5,
        })
        self.fields["experience_years"].widget.attrs.update({
            "placeholder": "Например: 5",
            "min": 0,
        })
        self.fields["city"].widget.attrs.update({
            "placeholder": "Например: София",
        })
        self.fields["address"].widget.attrs.update({
            "placeholder": "Например: бул. България 10",
        })
        self.fields["price_from"].widget.attrs.update({
            "placeholder": "Например: 50.00",
            "min": 0,
            "step": "0.01",
        })


class ClientProfileForm(forms.ModelForm):
    class Meta:
        model = ClientProfile
        fields = [
            "city",
            "address",
        ]
        labels = {
            "city": "Град",
            "address": "Адрес",
        }
        help_texts = {
            "city": "Посочете града, в който търсите услуги.",
            "address": "Можете да посочите адрес за по-лесна комуникация с майстора.",
        }
        error_messages = {
            "city": {
                "max_length": "Името на града не може да надвишава 100 символа.",
            },
            "address": {
                "max_length": "Адресът не може да надвишава 255 символа.",
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["city"].widget.attrs.update({
            "placeholder": "Например: София",
        })
        self.fields["address"].widget.attrs.update({
            "placeholder": "Например: бул. България 10",
        })


class UserLoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Потребителско име",
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Въведи потребителско име",
            "autofocus": True,
        }),
        error_messages={
            "required": "Моля, въведи потребителско име.",
        },
    )

    password = forms.CharField(
        label="Парола",
        strip=False,
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Въведи парола",
        }),
        error_messages={
            "required": "Моля, въведи парола.",
        },
    )

    error_messages = {
        "invalid_login": (
            "Невалидно потребителско име или парола."
        ),
        "inactive": "Този профил е неактивен.",
    }
