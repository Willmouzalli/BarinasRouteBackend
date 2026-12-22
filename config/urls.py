from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from accounts.api_views import GrupoViewSet, UsuarioViewSet
from core.api_views import (
    LineaViewSet,
    ParadaViewSet,
    PuntoInteresViewSet,
    ReporteIncidenteViewSet,
    RutaParadaViewSet,
    VarianteViewSet,
)

router = DefaultRouter()
router.register(r"lineas", LineaViewSet, basename="api-linea")
router.register(r"variantes", VarianteViewSet, basename="api-variante")
router.register(r"paradas", ParadaViewSet, basename="api-parada")
router.register(r"ruta-paradas", RutaParadaViewSet, basename="api-ruta-parada")
router.register(r"puntos-interes", PuntoInteresViewSet, basename="api-punto-interes")
router.register(r"incidentes", ReporteIncidenteViewSet, basename="api-incidente")
router.register(r"usuarios", UsuarioViewSet, basename="api-usuario")
router.register(r"grupos", GrupoViewSet, basename="api-grupo")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path("api/", include(router.urls)),
    path("api/", include("core.urls")),
    path("api/", include("accounts.urls")),
]
