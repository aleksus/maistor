
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import MasterProfile
from .models import Favorite

User = get_user_model()


class FavoriteViewsTests(TestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username="favorite_client",
            email="client@example.com",
            password="TestPassword123!",
            role=User.Role.CLIENT,
        )

        self.master_user = User.objects.create_user(
            username="favorite_master",
            email="master@example.com",
            password="TestPassword123!",
            role=User.Role.MASTER,
        )

        self.master_profile = MasterProfile.objects.create(
            user=self.master_user,
            description="Опитен майстор",
            experience_years=5,
            city="София",
        )

    def test_anonymous_user_is_redirected_to_login(self):
        response = self.client.get(reverse("favorite_list"))

        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_master_cannot_access_favorite_list(self):
        self.client.force_login(self.master_user)

        response = self.client.get(reverse("favorite_list"))

        self.assertRedirects(response, reverse("home"))

    def test_client_can_add_master_to_favorites(self):
        self.client.force_login(self.client_user)

        response = self.client.post(
            reverse(
                "toggle_favorite",
                args=[self.master_profile.pk],
            )
        )

        self.assertRedirects(
            response,
            reverse("master_detail", args=[self.master_profile.pk]),
        )
        self.assertTrue(
            Favorite.objects.filter(
                client=self.client_user,
                master=self.master_profile,
            ).exists()
        )

    def test_client_can_remove_master_from_favorites(self):
        Favorite.objects.create(
            client=self.client_user,
            master=self.master_profile,
        )
        self.client.force_login(self.client_user)

        response = self.client.post(
            reverse(
                "toggle_favorite",
                args=[self.master_profile.pk],
            )
        )

        self.assertRedirects(
            response,
            reverse("master_detail", args=[self.master_profile.pk]),
        )
        self.assertFalse(
            Favorite.objects.filter(
                client=self.client_user,
                master=self.master_profile,
            ).exists()
        )

    def test_favorite_list_contains_only_current_clients_favorites(self):
        another_client = User.objects.create_user(
            username="another_client",
            email="another@example.com",
            password="TestPassword123!",
            role=User.Role.CLIENT,
        )

        own_favorite = Favorite.objects.create(
            client=self.client_user,
            master=self.master_profile,
        )
        Favorite.objects.create(
            client=another_client,
            master=self.master_profile,
        )

        self.client.force_login(self.client_user)

        response = self.client.get(reverse("favorite_list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            list(response.context["favorites"]),
            [own_favorite],
        )
