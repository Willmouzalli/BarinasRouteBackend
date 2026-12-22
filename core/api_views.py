from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from .models import (
    Linea,
    Parada,
    PuntoInteres,
    ReporteIncidente,
    RutaParada,
    Variante,
)
from .permissions import (
    EsGestor,
    EsGestorOLecturaPublica,
    ParticipacionCiudadanaPermission,
)
from .serializers import (
    EstadoModeracionSerializer,
    LineaSerializer,
    ModeracionLoteResponseSerializer,
    ModeracionLoteSerializer,
    ParadaSerializer,
    PuntoInteresSerializer,
    ReporteIncidenteSerializer,
    RutaParadaSerializer,
    VarianteSerializer,
)


def _es_staff(user):
    return bool(user and user.is_authenticated and user.is_staff)


def _filtrar_entero(queryset, field, raw_value):
    if raw_value in (None, ""):
        return queryset
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        return queryset.none()
    return queryset.filter(**{field: value})


class LineaViewSet(viewsets.ModelViewSet):
    queryset = Linea.objects.all()
    serializer_class = LineaSerializer
    permission_classes = [EsGestorOLecturaPublica]

    def get_queryset(self):
        queryset = Linea.objects.prefetch_related(
            "variantes__rutaparada_set__parada"
        )
        if _es_staff(self.request.user):
            activo = self.request.query_params.get("activo")
            if activo is not None:
                normalized = activo.strip().lower()
                if normalized in ("true", "1"):
                    queryset = queryset.filter(activo=True)
                elif normalized in ("false", "0"):
                    queryset = queryset.filter(activo=False)
        else:
            queryset = queryset.filter(activo=True)

        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                Q(codigo__icontains=search) | Q(nombre__icontains=search)
            )
        return queryset


class VarianteViewSet(viewsets.ModelViewSet):
    queryset = Variante.objects.all()
    serializer_class = VarianteSerializer
    permission_classes = [EsGestorOLecturaPublica]

    def get_queryset(self):
        queryset = Variante.objects.select_related("linea").prefetch_related(
            "rutaparada_set__parada"
        )
        queryset = _filtrar_entero(
            queryset, "linea_id", self.request.query_params.get("linea")
        )
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(nombre__icontains=search)
        return queryset


class ParadaViewSet(viewsets.ModelViewSet):
    queryset = Parada.objects.all()
    serializer_class = ParadaSerializer
    permission_classes = [EsGestorOLecturaPublica]

    def get_queryset(self):
        queryset = Parada.objects.all().order_by("nombre")
        search = self.request.query_params.get("search")
        if search:
            queryset = queryset.filter(
                Q(nombre__icontains=search)
                | Q(referencia_popular__icontains=search)
            )
        return queryset


class RutaParadaViewSet(viewsets.ModelViewSet):
    queryset = RutaParada.objects.all()
    serializer_class = RutaParadaSerializer
    permission_classes = [EsGestor]

    def get_queryset(self):
        queryset = RutaParada.objects.select_related(
            "variante", "variante__linea", "parada"
        ).order_by("variante_id", "orden")
        queryset = _filtrar_entero(
            queryset, "variante_id", self.request.query_params.get("variante")
        )
        queryset = _filtrar_entero(
            queryset, "parada_id", self.request.query_params.get("parada")
        )
        return queryset


class PuntoInteresViewSet(viewsets.ModelViewSet):
    serializer_class = PuntoInteresSerializer
    permission_classes = [ParticipacionCiudadanaPermission]

    def get_queryset(self):
        queryset = PuntoInteres.objects.all()
        if not _es_staff(self.request.user):
            queryset = queryset.filter(estado="aprobado")

        params = self.request.query_params
        estado = params.get("estado")
        if estado:
            queryset = queryset.filter(estado=estado)
        categoria = params.get("categoria")
        if categoria:
            queryset = queryset.filter(categoria=categoria)
        search = params.get("search")
        if search:
            queryset = queryset.filter(
                Q(nombre__icontains=search) | Q(descripcion__icontains=search)
            )
        return queryset

    def perform_create(self, serializer):
        estado_inicial = "aprobado" if _es_staff(self.request.user) else "pendiente"
        serializer.save(estado=estado_inicial)

    @extend_schema(
        request=EstadoModeracionSerializer,
        responses=PuntoInteresSerializer,
    )
    @action(detail=True, methods=["patch"], url_path="moderar")
    def moderar(self, request, pk=None):
        punto = self.get_object()
        serializer = EstadoModeracionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        punto.estado = serializer.validated_data["estado"]
        punto.save(update_fields=["estado"])
        return Response(self.get_serializer(punto).data)

    @extend_schema(
        request=ModeracionLoteSerializer,
        responses=ModeracionLoteResponseSerializer,
    )
    @action(detail=False, methods=["post"], url_path="moderar-lote")
    def moderar_lote(self, request):
        serializer = ModeracionLoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ids = serializer.validated_data["ids"]
        estado = serializer.validated_data["estado"]

        queryset = PuntoInteres.objects.filter(pk__in=ids)
        encontrados = list(queryset.values_list("pk", flat=True))
        faltantes = sorted(set(ids) - set(encontrados))
        if faltantes:
            raise ValidationError({"ids": f"No existen los IDs: {faltantes}"})

        actualizados = queryset.update(estado=estado)
        return Response(
            {
                "actualizados": actualizados,
                "estado": estado,
                "ids": ids,
            }
        )


class ReporteIncidenteViewSet(viewsets.ModelViewSet):
    serializer_class = ReporteIncidenteSerializer
    permission_classes = [ParticipacionCiudadanaPermission]

    def get_queryset(self):
        queryset = ReporteIncidente.objects.select_related("linea", "usuario")
        if not _es_staff(self.request.user):
            queryset = queryset.filter(
                estado="aprobado",
                latitud__isnull=False,
                longitud__isnull=False,
            )

        params = self.request.query_params
        estado = params.get("estado")
        if estado:
            queryset = queryset.filter(estado=estado)
        tipo = params.get("tipo")
        if tipo:
            queryset = queryset.filter(tipo=tipo)
        queryset = _filtrar_entero(queryset, "linea_id", params.get("linea"))
        search = params.get("search")
        if search:
            queryset = queryset.filter(
                Q(titulo__icontains=search) | Q(descripcion__icontains=search)
            )
        return queryset

    def perform_create(self, serializer):
        user = self.request.user
        estado_inicial = "aprobado" if _es_staff(user) else "pendiente"
        usuario = user if user.is_authenticated else None
        serializer.save(usuario=usuario, estado=estado_inicial)

    @extend_schema(
        request=EstadoModeracionSerializer,
        responses=ReporteIncidenteSerializer,
    )
    @action(detail=True, methods=["patch"], url_path="moderar")
    def moderar(self, request, pk=None):
        reporte = self.get_object()
        serializer = EstadoModeracionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reporte.estado = serializer.validated_data["estado"]
        reporte.save(update_fields=["estado"])
        return Response(self.get_serializer(reporte).data)

    @extend_schema(
        request=ModeracionLoteSerializer,
        responses=ModeracionLoteResponseSerializer,
    )
    @action(detail=False, methods=["post"], url_path="moderar-lote")
    def moderar_lote(self, request):
        serializer = ModeracionLoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ids = serializer.validated_data["ids"]
        estado = serializer.validated_data["estado"]

        queryset = ReporteIncidente.objects.filter(pk__in=ids)
        encontrados = list(queryset.values_list("pk", flat=True))
        faltantes = sorted(set(ids) - set(encontrados))
        if faltantes:
            raise ValidationError({"ids": f"No existen los IDs: {faltantes}"})

        actualizados = queryset.update(estado=estado)
        return Response(
            {
                "actualizados": actualizados,
                "estado": estado,
                "ids": ids,
            }
        )
