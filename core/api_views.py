from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import (
    PuntoInteres,
    Parada,
    Linea,
    Variante,
    ReporteIncidente,
)
from .serializers import (
    PuntoInteresSerializer,
    ParadaSerializer,
    LineaSerializer,
    VarianteSerializer,
    ReporteIncidenteSerializer,
)
from .permissions import EsGestorOLecturaPublica, ParticipacionCiudadanaPermission


class LineaViewSet(viewsets.ModelViewSet):
    queryset = Linea.objects.filter(activo=True).prefetch_related(
        "variantes__rutaparada_set__parada"
    )
    serializer_class = LineaSerializer
    permission_classes = [EsGestorOLecturaPublica]


class VarianteViewSet(viewsets.ModelViewSet):
    queryset = Variante.objects.select_related("linea").prefetch_related(
        "rutaparada_set__parada"
    )
    serializer_class = VarianteSerializer
    permission_classes = [EsGestorOLecturaPublica]


class ParadaViewSet(viewsets.ModelViewSet):
    queryset = Parada.objects.all()
    serializer_class = ParadaSerializer
    permission_classes = [EsGestorOLecturaPublica]


class PuntoInteresViewSet(viewsets.ModelViewSet):
    serializer_class = PuntoInteresSerializer
    permission_classes = [ParticipacionCiudadanaPermission]

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.is_staff:
            return PuntoInteres.objects.all()
        return PuntoInteres.objects.filter(estado="aprobado")

    def perform_create(self, serializer):
        estado_inicial = "aprobado" if self.request.user.is_staff else "pendiente"
        serializer.save(estado=estado_inicial)

    @action(detail=True, methods=["patch"], url_path="moderar")
    def moderar(self, request, pk=None):
        punto = self.get_object()
        nuevo_estado = request.data.get("estado")
        if nuevo_estado not in ["aprobado", "rechazado", "pendiente"]:
            return Response({"error": "Estado no válido"}, status=400)
        punto.estado = nuevo_estado
        punto.save(update_fields=["estado"])
        return Response(self.get_serializer(punto).data)


class ReporteIncidenteViewSet(viewsets.ModelViewSet):
    serializer_class = ReporteIncidenteSerializer
    permission_classes = [ParticipacionCiudadanaPermission]

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.is_staff:
            return ReporteIncidente.objects.select_related("linea", "usuario").all()
        return ReporteIncidente.objects.select_related("linea").filter(estado="aprobado")

    def perform_create(self, serializer):
        estado_inicial = "aprobado" if self.request.user.is_staff else "pendiente"
        serializer.save(usuario=self.request.user, estado=estado_inicial)

    @action(detail=True, methods=["patch"], url_path="moderar")
    def moderar(self, request, pk=None):
        reporte = self.get_object()
        nuevo_estado = request.data.get("estado")
        if nuevo_estado not in ["aprobado", "rechazado", "pendiente"]:
            return Response({"error": "Estado no válido"}, status=400)
        reporte.estado = nuevo_estado
        reporte.save(update_fields=["estado"])
        return Response(self.get_serializer(reporte).data)