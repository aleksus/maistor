from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .forms import (
    MasterProfileForm,
    UserRegisterForm,
    ClientProfileForm,
    UserLoginForm,
)
from .models import ClientProfile
from .models import MasterProfile

User = get_user_model()


class MasterProfileFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="test_master",
            email="master@example.com",
            password="TestPassword123!",
            role=User.Role.MASTER,
        )

        self.profile = MasterProfile.objects.create(
            user=self.user,
            description="Опитен майстор",
            experience_years=5,
            city="София",
        )

    def test_username_and_email_are_initially_populated(self):
        form = MasterProfileForm(instance=self.profile)

        self.assertEqual(
            form["username"].value(),
            "test_master",
        )
        self.assertEqual(
            form["email"].value(),
            "master@example.com",
        )

    def test_username_and_email_fields_are_disabled(self):
        form = MasterProfileForm(instance=self.profile)

        self.assertTrue(form.fields["username"].disabled)
        self.assertTrue(form.fields["email"].disabled)

    def test_submitted_username_and_email_cannot_be_changed(self):
        form = MasterProfileForm(
            data={
                "username": "changed_username",
                "email": "changed@example.com",
                "description": "Ново описание",
                "experience_years": 6,
                "city": "Пловдив",
                "address": "",
                "price_from": "",
                "services": [],
            },
            instance=self.profile,
        )

        self.assertTrue(form.is_valid(), form.errors)
        form.save()

        self.user.refresh_from_db()

        self.assertEqual(self.user.username, "test_master")
        self.assertEqual(self.user.email, "master@example.com")
        self.assertEqual(
            self.profile.description,
            "Ново описание",
        )


class ClientProfileUpdateViewTests(TestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username="test_client",
            email="client@example.com",
            password="TestPassword123!",
            role=User.Role.CLIENT,
        )

        self.profile = ClientProfile.objects.create(
            user=self.client_user,
            city="София",
            address="бул. България 10",
        )

        self.url = reverse("client_profile_setup")

    def test_client_can_access_own_profile(self):
        self.client.force_login(self.client_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response,
            "accounts/client_profile_setup.html",
        )

    def test_client_can_update_own_profile(self):
        self.client.force_login(self.client_user)

        response = self.client.post(
            self.url,
            {
                "city": "Пловдив",
                "address": "ул. Главна 15",
            },
        )

        self.profile.refresh_from_db()

        self.assertRedirects(response, reverse("home"))
        self.assertEqual(self.profile.city, "Пловдив")
        self.assertEqual(
            self.profile.address,
            "ул. Главна 15",
        )

    def test_master_cannot_access_client_profile(self):
        master = User.objects.create_user(
            username="test_master",
            email="master@example.com",
            password="TestPassword123!",
            role=User.Role.MASTER,
        )

        self.client.force_login(master)

        response = self.client.get(self.url)

        self.assertRedirects(response, reverse("home"))

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("next=", response.url)


class UserRegisterFormTests(TestCase):
    def test_valid_client_registration(self):
        form = UserRegisterForm(data={
            "username": "newclient",
            "email": "newclient@example.com",
            "phone": "0888123456",
            "role": User.Role.CLIENT,
            "password1": "StrongPassword123!",
            "password2": "StrongPassword123!",
        })

        self.assertTrue(form.is_valid(), form.errors)

    def test_valid_master_registration(self):
        form = UserRegisterForm(data={
            "username": "newmaster",
            "email": "newmaster@example.com",
            "phone": "0888123456",
            "role": User.Role.MASTER,
            "password1": "StrongPassword123!",
            "password2": "StrongPassword123!",
        })

        self.assertTrue(form.is_valid(), form.errors)

    def test_invalid_role_is_rejected(self):
        form = UserRegisterForm(data={
            "username": "invalidrole",
            "email": "invalid@example.com",
            "phone": "0888123456",
            "role": "admin",
            "password1": "StrongPassword123!",
            "password2": "StrongPassword123!",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("role", form.errors)

    def test_password_mismatch_is_rejected(self):
        form = UserRegisterForm(data={
            "username": "passwordtest",
            "email": "password@example.com",
            "phone": "0888123456",
            "role": User.Role.CLIENT,
            "password1": "StrongPassword123!",
            "password2": "DifferentPassword123!",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("password2", form.errors)

    def test_invalid_email_is_rejected(self):
        form = UserRegisterForm(data={
            "username": "bademail",
            "email": "not-an-email",
            "phone": "0888123456",
            "role": User.Role.CLIENT,
            "password1": "StrongPassword123!",
            "password2": "StrongPassword123!",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_registration_fields_have_custom_labels_and_placeholders(self):
        form = UserRegisterForm()

        self.assertEqual(form.fields["username"].label, "Потребителско име")
        self.assertEqual(
            form.fields["username"].widget.attrs["placeholder"],
            "Например: ivan123",
        )
        self.assertEqual(
            form.fields["email"].widget.attrs["placeholder"],
            "Например: ivan@example.com",
        )
        self.assertEqual(
            form.fields["password1"].label,
            "Парола",
        )


class ClientProfileFormTests(TestCase):
    def test_city_and_address_have_placeholders(self):
        form = ClientProfileForm()

        self.assertEqual(
            form.fields["city"].widget.attrs["placeholder"],
            "Например: София",
        )
        self.assertEqual(
            form.fields["address"].widget.attrs["placeholder"],
            "Например: бул. България 10",
        )

    def test_city_max_length_is_validated(self):
        form = ClientProfileForm(data={
            "city": "А" * 101,
            "address": "",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("city", form.errors)

    def test_address_max_length_is_validated(self):
        form = ClientProfileForm(data={
            "city": "София",
            "address": "А" * 256,
        })

        self.assertFalse(form.is_valid())
        self.assertIn("address", form.errors)


class SetupGroupsCommandTests(TestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username="groups_client",
            email="groups_client@example.com",
            password="TestPassword123!",
            role=User.Role.CLIENT,
        )
        self.master_user = User.objects.create_user(
            username="groups_master",
            email="groups_master@example.com",
            password="TestPassword123!",
            role=User.Role.MASTER,
        )

        call_command("setup_groups")

    def test_both_groups_are_created(self):
        self.assertTrue(
            Group.objects.filter(name="Клиенти").exists()
        )
        self.assertTrue(
            Group.objects.filter(name="Майстори").exists()
        )

    def test_client_group_has_expected_permissions(self):
        group = Group.objects.get(name="Клиенти")

        actual_permissions = set(
            group.permissions.values_list(
                "content_type__app_label",
                "codename",
            )
        )

        expected_permissions = {
            ("requests", "add_jobrequest"),
            ("requests", "view_jobrequest"),
            ("requests", "change_jobrequest"),
            ("requests", "delete_jobrequest"),
            ("offers", "view_offer"),
            ("services", "view_service"),
            ("services", "view_servicecategory"),
            ("reviews", "add_review"),
            ("reviews", "change_review"),
            ("reviews", "delete_review"),
        }

        self.assertEqual(actual_permissions, expected_permissions)

    def test_master_group_has_expected_permissions(self):
        group = Group.objects.get(name="Майстори")

        actual_permissions = set(
            group.permissions.values_list(
                "content_type__app_label",
                "codename",
            )
        )

        expected_permissions = {
            ("requests", "view_jobrequest"),
            ("requests", "change_jobrequest"),
            ("offers", "add_offer"),
            ("offers", "view_offer"),
            ("offers", "change_offer"),
            ("offers", "delete_offer"),
            ("services", "view_service"),
            ("services", "view_servicecategory"),
        }

        self.assertEqual(actual_permissions, expected_permissions)

    def test_existing_users_are_assigned_to_correct_groups(self):
        self.assertTrue(
            self.client_user.groups.filter(name="Клиенти").exists()
        )
        self.assertTrue(
            self.master_user.groups.filter(name="Майстори").exists()
        )

    def test_command_can_be_run_more_than_once(self):
        call_command("setup_groups")

        self.assertEqual(
            Group.objects.filter(name="Клиенти").count(),
            1,
        )
        self.assertEqual(
            Group.objects.filter(name="Майстори").count(),
            1,
        )


class RegisterGroupAssignmentTests(TestCase):
    def test_client_is_added_to_clients_group(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "registered_client",
                "email": "registered_client@example.com",
                "phone": "0888123456",
                "role": User.Role.CLIENT,
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            },
        )

        self.assertRedirects(
            response,
            reverse("client_profile_setup"),
        )

        user = User.objects.get(username="registered_client")

        self.assertTrue(
            user.groups.filter(name="Клиенти").exists()
        )
        self.assertTrue(
            ClientProfile.objects.filter(user=user).exists()
        )

    def test_master_is_added_to_masters_group(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "registered_master",
                "email": "registered_master@example.com",
                "phone": "0888123456",
                "role": User.Role.MASTER,
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            },
        )

        self.assertRedirects(
            response,
            reverse("master_profile_setup"),
        )

        user = User.objects.get(username="registered_master")

        self.assertTrue(
            user.groups.filter(name="Майстори").exists()
        )
        self.assertTrue(
            MasterProfile.objects.filter(user=user).exists()
        )


class UserLoginFormTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="login_test",
            email="login@example.com",
            password="StrongPassword123!",
            role=User.Role.CLIENT,
        )

    def test_login_form_has_custom_labels_and_placeholders(self):
        form = UserLoginForm()

        self.assertEqual(
            form.fields["username"].label,
            "Потребителско име",
        )
        self.assertEqual(
            form.fields["password"].label,
            "Парола",
        )
        self.assertEqual(
            form.fields["username"].widget.attrs["placeholder"],
            "Въведи потребителско име",
        )
        self.assertEqual(
            form.fields["password"].widget.attrs["placeholder"],
            "Въведи парола",
        )

    def test_valid_credentials_are_accepted(self):
        form = UserLoginForm(
            request=None,
            data={
                "username": "login_test",
                "password": "StrongPassword123!",
            },
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_invalid_password_is_rejected(self):
        form = UserLoginForm(
            request=None,
            data={
                "username": "login_test",
                "password": "WrongPassword123!",
            },
        )

        self.assertFalse(form.is_valid())
        self.assertIn(
            "Невалидно потребителско име или парола.",
            form.non_field_errors(),
        )

    def test_missing_credentials_are_rejected(self):
        form = UserLoginForm(
            request=None,
            data={
                "username": "",
                "password": "",
            },
        )

        self.assertFalse(form.is_valid())
        self.assertIn("username", form.errors)
        self.assertIn("password", form.errors)


class UserLoginViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="login_view_test",
            email="loginview@example.com",
            password="StrongPassword123!",
            role=User.Role.CLIENT,
        )
        self.url = reverse("login")

    def test_login_page_uses_custom_form(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(
            response.context["form"],
            UserLoginForm,
        )

    def test_user_can_login_with_valid_credentials(self):
        response = self.client.post(
            self.url,
            {
                "username": "login_view_test",
                "password": "StrongPassword123!",
            },
        )

        self.assertRedirects(response, reverse("home"))

    def test_invalid_credentials_show_custom_error(self):
        response = self.client.post(
            self.url,
            {
                "username": "login_view_test",
                "password": "WrongPassword123!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Невалидно потребителско име или парола.",
        )
