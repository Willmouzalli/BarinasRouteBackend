from rest_framework import serializers

from .models import (
    Linea,
    Parada,
    PuntoInteres,
    ReporteIncidente,
    RutaParada,
    Variante,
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
        fields = [
            "id",
            "variante",
            "orden",
            "tiempo_desde_inicio_min",
            "parada",
            "parada_id",
        ]
        validators = []

    def validate(self, attrs):
        variante = attrs.get("variante", getattr(self.instance, "variante", None))
        orden = attrs.get("orden", getattr(self.instance, "orden", None))
        if variante is not None and orden is not None:
            existente = RutaParada.objects.filter(variante=variante, orden=orden)
            if self.instance is not None:
                existente = existente.exclude(pk=self.instance.pk)
            if existente.exists():
                raise serializers.ValidationError(
                    {"orden": "Ya existe una parada con ese orden en la variante."}
                )
        return attrs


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


class EstadoModeracionSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(
        choices=[("pendiente", "Pendiente"), ("aprobado", "Aprobado"), ("rechazado", "Rechazado")]
    )


class ModeracionLoteSerializer(EstadoModeracionSerializer):
    ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1), allow_empty=False
    )

    def validate_ids(self, value):
        if len(value) != len(set(value)):
            raise serializers.ValidationError("No se permiten IDs duplicados.")
        return value


class ModeracionLoteResponseSerializer(serializers.Serializer):
    actualizados = serializers.IntegerField()
    estado = serializers.CharField()
    ids = serializers.ListField(child=serializers.IntegerField())


class ErrorSerializer(serializers.Serializer):
    error = serializers.CharField()


class DestinoBusquedaSerializer(serializers.Serializer):
    nombre = serializers.CharField()
    descripcion = serializers.CharField(allow_blank=True)
    lat = serializers.FloatField()
    lng = serializers.FloatField()


class AlternativaBusquedaSerializer(serializers.Serializer):
    linea_codigo = serializers.CharField()
    linea_nombre = serializers.CharField()
    color = serializers.CharField()
    variante = serializers.CharField()
    sentido = serializers.CharField()
    parada_nombre = serializers.CharField()
    referencia = serializers.CharField(allow_blank=True)
    distancia_caminata = serializers.CharField()
    tiempo_estimado = serializers.CharField()
    lat = serializers.FloatField()
    lng = serializers.FloatField()


class BuscarRutaResponseSerializer(serializers.Serializer):
    destino = DestinoBusquedaSerializer()
    alternativas = AlternativaBusquedaSerializer(many=True)


class ParadaCercanaSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nombre = serializers.CharField()
    referencia = serializers.CharField(allow_blank=True)
    latitud = serializers.FloatField()
    longitud = serializers.FloatField()
    distancia_metros = serializers.FloatField()


class ParadasCercanasResponseSerializer(serializers.Serializer):
    paradas = ParadaCercanaSerializer(many=True)


class ParadaCaminataSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nombre = serializers.CharField()
    referencia = serializers.CharField(allow_blank=True)
    lat = serializers.FloatField()
    lon = serializers.FloatField()
    caminata_m = serializers.FloatField()


class ParadaTramoSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nombre = serializers.CharField()
    referencia = serializers.CharField(allow_blank=True)
    orden = serializers.IntegerField()
    lat = serializers.FloatField()
    lon = serializers.FloatField()


class OpcionRutaSerializer(serializers.Serializer):
    linea_codigo = serializers.CharField()
    linea_nombre = serializers.CharField()
    variante_nombre = serializers.CharField()
    sentido = serializers.CharField()
    parada_subida = ParadaCaminataSerializer()
    parada_bajada = ParadaCaminataSerializer()
    paradas_recorrido = serializers.IntegerField()
    caminata_total_m = serializers.FloatField()
    minutos_estimados = serializers.IntegerField()
    coordenadas_ruta = serializers.ListField(
        child=serializers.ListField(child=serializers.FloatField())
    )
    paradas_tramo = ParadaTramoSerializer(many=True)


class RecomendarRutasResponseSerializer(serializers.Serializer):
    total = serializers.IntegerField(required=False)
    mensaje = serializers.CharField(required=False)
    opciones = OpcionRutaSerializer(many=True)
