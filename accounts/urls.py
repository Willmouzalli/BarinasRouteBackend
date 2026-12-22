from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .api_views import MeView, RegistroView

urlpatterns = [
    path("auth/registro/", RegistroView.as_view(), name="api-auth-registro"),
    path("auth/login/", TokenObtainPairView.as_view(), name="api-auth-login"),
    path("auth/refresh/", TokenRefreshView.as_view(), name="api-auth-refresh"),
    path("auth/me/", MeView.as_view(), name="api-auth-me"),
]
