from django.contrib.auth.models import User
from django.test import TestCase, override_settings

from .models import Profile


class ProfileSignalTests(TestCase):
    def test_regular_user_gets_profile_and_group(self):
        user = User.objects.create_user(username="ciudadano", password="test-pass-123")

        profile = Profile.objects.get(user=user)
        self.assertEqual(profile.role, "usuario")
        self.assertTrue(user.groups.filter(name="Usuario").exists())

    def test_superuser_gets_admin_profile_and_group(self):
        user = User.objects.create_superuser(
            username="admin", email="admin@example.com", password="test-pass-123"
        )

        profile = Profile.objects.get(user=user)
        self.assertEqual(profile.role, "administrador")
        self.assertTrue(user.groups.filter(name="Administrador").exists())


@override_settings(SECURE_SSL_REDIRECT=False)
class AuthPagesTests(TestCase):
    def test_home_renders_for_authenticated_user_without_profile_error(self):
        user = User.objects.create_user(username="viajero", password="test-pass-123")
        self.client.force_login(user)

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
