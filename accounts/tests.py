from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import Profile

PASSWORD = "ClaveSegura2026!"


class ProfileSignalTests(TestCase):
    def test_regular_user_gets_profile_and_group(self):
        user = User.objects.create_user(username="ciudadano", password=PASSWORD)

        profile = Profile.objects.get(user=user)
        self.assertEqual(profile.role, "usuario")
        self.assertTrue(user.groups.filter(name="Usuario").exists())

    def test_superuser_gets_admin_profile_and_group(self):
        user = User.objects.create_superuser(
            username="admin", email="admin@example.com", password=PASSWORD
        )

        profile = Profile.objects.get(user=user)
        self.assertEqual(profile.role, "administrador")
        self.assertTrue(user.groups.filter(name="Administrador").exists())


@override_settings(SECURE_SSL_REDIRECT=False)
class AuthAPITests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_register_creates_user_profile_and_group(self):
        response = self.client.post(
            "/api/auth/registro/",
            {
                "username": "nuevo",
                "first_name": "Nuevo",
                "last_name": "Usuario",
                "email": "nuevo@example.com",
                "password": PASSWORD,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertNotIn("password", response.json())
        user = User.objects.get(username="nuevo")
        self.assertEqual(user.profile.role, "usuario")
        self.assertTrue(user.groups.filter(name="Usuario").exists())

    def test_login_refresh_and_me_use_jwt(self):
        User.objects.create_user(username="viajero", password=PASSWORD)

        login = self.client.post(
            "/api/auth/login/",
            {"username": "viajero", "password": PASSWORD},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        access = login.json()["access"]
        refresh = login.json()["refresh"]

        refresh_response = self.client.post(
            "/api/auth/refresh/", {"refresh": refresh}, format="json"
        )
        self.assertEqual(refresh_response.status_code, 200)
        self.assertIn("access", refresh_response.json())

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["username"], "viajero")
        self.assertEqual(me.json()["profile"]["role"], "usuario")
        self.assertIn("Usuario", me.json()["groups_nombres"])

    def test_admin_login_page_still_served(self):
        response = self.client.get("/admin/login/")

        self.assertEqual(response.status_code, 200)

    def test_me_requires_jwt_and_rejects_session_only(self):
        user = User.objects.create_user(username="sesion", password=PASSWORD)
        self.client.force_login(user)

        response = self.client.get("/api/auth/me/")

        self.assertEqual(response.status_code, 401)

    def test_me_patch_updates_only_own_allowed_fields(self):
        user = User.objects.create_user(username="perfil", password=PASSWORD)
        self.client.force_authenticate(user=user)

        response = self.client.patch(
            "/api/auth/me/",
            {
                "first_name": "Ana",
                "is_staff": True,
                "profile": {"telefono": "0414-0000000", "role": "administrador"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertEqual(user.first_name, "Ana")
        self.assertFalse(user.is_staff)
        self.assertEqual(user.profile.role, "usuario")
        self.assertEqual(user.profile.telefono, "0414-0000000")


@override_settings(SECURE_SSL_REDIRECT=False)
class UsuariosPanelAPITests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()

    def test_staff_can_list_users_but_not_superusers(self):
        User.objects.create_superuser(
            username="root", email="root@example.com", password=PASSWORD
        )
        staff = User.objects.create_user(
            username="gestor", password=PASSWORD, is_staff=True
        )
        self.client.force_authenticate(user=staff)

        response = self.client.get("/api/usuarios/")

        self.assertEqual(response.status_code, 200)
        usernames = [item["username"] for item in response.json()]
        self.assertIn("gestor", usernames)
        self.assertNotIn("root", usernames)

    def test_non_superuser_staff_cannot_assign_is_staff(self):
        staff = User.objects.create_user(
            username="gestor2", password=PASSWORD, is_staff=True
        )
        self.client.force_authenticate(user=staff)

        response = self.client.post(
            "/api/usuarios/",
            {
                "username": "nuevo_staff",
                "password": PASSWORD,
                "email": "nuevo_staff@example.com",
                "is_staff": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("is_staff", response.json())

    def test_superuser_can_create_user_with_profile_and_staff(self):
        admin = User.objects.create_superuser(
            username="root2", email="root2@example.com", password=PASSWORD
        )
        self.client.force_authenticate(user=admin)

        response = self.client.post(
            "/api/usuarios/",
            {
                "username": "gestor_nuevo",
                "password": PASSWORD,
                "email": "gestor@example.com",
                "is_staff": True,
                "profile": {
                    "role": "gestor",
                    "telefono": "0424-1111111",
                    "comunidad_sector": "Centro",
                },
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username="gestor_nuevo")
        self.assertTrue(user.is_staff)
        self.assertEqual(user.profile.role, "gestor")
        self.assertEqual(user.profile.telefono, "0424-1111111")

    def test_groups_endpoint_requires_staff(self):
        ciudadano = User.objects.create_user(username="ciudadano2", password=PASSWORD)
        self.client.force_authenticate(user=ciudadano)
        forbidden = self.client.get("/api/grupos/")
        self.assertEqual(forbidden.status_code, 403)

        staff = User.objects.create_user(
            username="gestor3", password=PASSWORD, is_staff=True
        )
        self.client.force_authenticate(user=staff)
        allowed = self.client.get("/api/grupos/")
        self.assertEqual(allowed.status_code, 200)
        self.assertIsInstance(allowed.json(), list)
