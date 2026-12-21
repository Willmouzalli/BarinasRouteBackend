from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from core.api_views import (
    LineaViewSet,
    VarianteViewSet,
    ParadaViewSet,
    PuntoInteresViewSet,
    ReporteIncidenteViewSet,
)

router = DefaultRouter()
router.register(r"lineas", LineaViewSet, basename="api-linea")
router.register(r"variantes", VarianteViewSet, basename="api-variante")
router.register(r"paradas", ParadaViewSet, basename="api-parada")
router.register(r"puntos-interes", PuntoInteresViewSet, basename="api-punto-interes")
router.register(r"incidentes", ReporteIncidenteViewSet, basename="api-incidente")

urlpatterns = [
    path('admin/', admin.site.urls),
    path("api/", include(router.urls)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path('accounts/', include('accounts.urls')),
    path('', include('core.urls')),
]