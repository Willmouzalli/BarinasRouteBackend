from rest_framework import serializers
from .models import (
    PuntoInteres,
    Parada,
    Linea,
    Variante,
    RutaParada,
    ReporteIncidente,
)


class PuntoInteresSerializer(serializers.ModelSerializer):
    categoria_display = serializers.CharField(source="get_categoria_display", read_only=True)
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)

    class Meta:
        model = PuntoInteres
        fields = [
            "id",
            "nombre",
            "categoria",
            "categoria_display",
            "descripcion",
            "latitud",
            "longitud",
            "estado",
            "estado_display",
        ]
        read_only_fields = ["estado"]


class ParadaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Parada
        fields = ["id", "nombre", "referencia_popular", "latitud", "longitud"]


class RutaParadaSerializer(serializers.ModelSerializer):
    parada = ParadaSerializer(read_only=True)
    parada_id = serializers.PrimaryKeyRelatedField(
        queryset=Parada.objects.all(), source="parada", write_only=True
    )

    class Meta:
        model = RutaParada
        fields = ["id", "orden", "tiempo_desde_inicio_min", "parada", "parada_id"]


class VarianteSerializer(serializers.ModelSerializer):
    sentido_display = serializers.CharField(source="get_sentido_display", read_only=True)
    linea_codigo = serializers.CharField(source="linea.codigo", read_only=True)
    linea_nombre = serializers.CharField(source="linea.nombre", read_only=True)
    paradas_detalle = RutaParadaSerializer(
        source="rutaparada_set", many=True, read_only=True
    )

    class Meta:
        model = Variante
        fields = [
            "id",
            "linea",
            "linea_codigo",
            "linea_nombre",
            "nombre",
            "sentido",
            "sentido_display",
            "tiempo_estimado_min",
            "paradas_detalle",
        ]


class LineaSerializer(serializers.ModelSerializer):
    variantes = VarianteSerializer(many=True, read_only=True)

    class Meta:
        model = Linea
        fields = ["id", "nombre", "codigo", "color_hex", "tarifa", "activo", "variantes"]


class ReporteIncidenteSerializer(serializers.ModelSerializer):
    tipo_display = serializers.CharField(source="get_tipo_display", read_only=True)
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    linea_nombre = serializers.CharField(source="linea.nombre", read_only=True)

    class Meta:
        model = ReporteIncidente
        fields = [
            "id",
            "usuario",
            "linea",
            "linea_nombre",
            "tipo",
            "tipo_display",
            "titulo",
            "descripcion",
            "estado",
            "estado_display",
            "fecha_creacion",
            "latitud",
            "longitud",
        ]
        read_only_fields = ["usuario", "estado", "fecha_creacion"]