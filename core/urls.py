from django.urls import path

from .public_views import (
    BuscarRutaAPIView,
    ParadasCercanasAPIView,
    RecomendarRutasAPIView,
)

urlpatterns = [
    path("buscar/", BuscarRutaAPIView.as_view(), name="api-buscar-ruta"),
    path(
        "paradas-cercanas/",
        ParadasCercanasAPIView.as_view(),
        name="api-paradas-cercanas",
    ),
    path(
        "recomendar-rutas/",
        RecomendarRutasAPIView.as_view(),
        name="api-recomendar-rutas",
    ),
]
