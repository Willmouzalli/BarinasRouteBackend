from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Parada, PuntoInteres, RutaParada
from .serializers import (
    BuscarRutaResponseSerializer,
    ErrorSerializer,
    ParadasCercanasResponseSerializer,
    RecomendarRutasResponseSerializer,
)
from .utils import calcular_distancia_metros


def _obtener_referencia_parada(parada):
    return (
        getattr(parada, "referencia_popular", None)
        or getattr(parada, "referencia", None)
        or getattr(parada, "descripcion", "")
        or ""
    )


class BuscarRutaAPIView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Buscar paradas y líneas cercanas a un destino",
        parameters=[
            OpenApiParameter(
                name="q",
                type=str,
                location=OpenApiParameter.QUERY,
                required=False,
                description="Nombre o parte del nombre del punto de interés.",
            ),
            OpenApiParameter(
                name="punto_id",
                type=int,
                location=OpenApiParameter.QUERY,
                required=False,
                description="ID del punto de interés aprobado.",
            ),
        ],
        responses={
            200: BuscarRutaResponseSerializer,
            404: ErrorSerializer,
        },
    )
    def get(self, request):
        query = request.query_params.get("q", "").strip()
        punto_id = request.query_params.get("punto_id")

        destino = None
        if punto_id:
            try:
                destino = PuntoInteres.objects.filter(
                    id=int(punto_id), estado="aprobado"
                ).first()
            except (TypeError, ValueError):
                destino = None
        elif query:
            destino = PuntoInteres.objects.filter(
                nombre__icontains=query, estado="aprobado"
            ).first()

        if not destino:
            return Response(
                {"error": "Destino no encontrado en los puntos registrados."},
                status=status.HTTP_404_NOT_FOUND,
            )

        paradas_cercanas = []
        for parada in Parada.objects.all():
            distancia = calcular_distancia_metros(
                destino.latitud, destino.longitud, parada.latitud, parada.longitud
            )
            if distancia <= 1200:
                paradas_cercanas.append(
                    {
                        "parada": parada,
                        "distancia_metros": round(distancia),
                    }
                )

        paradas_cercanas.sort(key=lambda item: item["distancia_metros"])

        alternativas = []
        for item in paradas_cercanas:
            parada_obj = item["parada"]
            rutas_parada = RutaParada.objects.filter(
                parada=parada_obj
            ).select_related("variante", "variante__linea")

            for ruta_parada in rutas_parada:
                variante = ruta_parada.variante
                alternativas.append(
                    {
                        "linea_codigo": variante.linea.codigo,
                        "linea_nombre": variante.linea.nombre,
                        "color": variante.linea.color_hex,
                        "variante": variante.nombre,
                        "sentido": variante.get_sentido_display(),
                        "parada_nombre": parada_obj.nombre,
                        "referencia": _obtener_referencia_parada(parada_obj),
                        "distancia_caminata": f"{item['distancia_metros']} m",
                        "tiempo_estimado": f"~{variante.tiempo_estimado_min} min de trayecto",
                        "lat": float(parada_obj.latitud),
                        "lng": float(parada_obj.longitud),
                    }
                )

        return Response(
            {
                "destino": {
                    "nombre": destino.nombre,
                    "descripcion": destino.descripcion or "",
                    "lat": float(destino.latitud),
                    "lng": float(destino.longitud),
                },
                "alternativas": alternativas,
            }
        )


class ParadasCercanasAPIView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Listar paradas cercanas a una coordenada GPS",
        parameters=[
            OpenApiParameter(
                name="lat",
                type=float,
                location=OpenApiParameter.QUERY,
                required=True,
                description="Latitud del usuario.",
            ),
            OpenApiParameter(
                name="lon",
                type=float,
                location=OpenApiParameter.QUERY,
                required=True,
                description="Longitud del usuario.",
            ),
        ],
        responses={
            200: ParadasCercanasResponseSerializer,
            400: ErrorSerializer,
        },
    )
    def get(self, request):
        lat_usuario = request.query_params.get("lat")
        lon_usuario = request.query_params.get("lon")

        if not lat_usuario or not lon_usuario:
            return Response(
                {"error": "Faltan las coordenadas GPS"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            lat_u = float(lat_usuario)
            lon_u = float(lon_usuario)
        except ValueError:
            return Response(
                {"error": "Coordenadas GPS inválidas"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        paradas_cercanas = []
        for parada in Parada.objects.all():
            distancia = calcular_distancia_metros(
                lat_u, lon_u, parada.latitud, parada.longitud
            )
            if distancia <= 600:
                paradas_cercanas.append(
                    {
                        "id": parada.id,
                        "nombre": parada.nombre,
                        "referencia": _obtener_referencia_parada(parada),
                        "latitud": float(parada.latitud),
                        "longitud": float(parada.longitud),
                        "distancia_metros": distancia,
                    }
                )

        paradas_cercanas.sort(key=lambda item: item["distancia_metros"])
        return Response({"paradas": paradas_cercanas})


class RecomendarRutasAPIView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(
        summary="Recomendar opciones de ruta entre origen y destino",
        parameters=[
            OpenApiParameter(
                name="lat_origen",
                type=float,
                location=OpenApiParameter.QUERY,
                required=True,
            ),
            OpenApiParameter(
                name="lon_origen",
                type=float,
                location=OpenApiParameter.QUERY,
                required=True,
            ),
            OpenApiParameter(
                name="lat_destino",
                type=float,
                location=OpenApiParameter.QUERY,
                required=True,
            ),
            OpenApiParameter(
                name="lon_destino",
                type=float,
                location=OpenApiParameter.QUERY,
                required=True,
            ),
        ],
        responses={
            200: RecomendarRutasResponseSerializer,
            400: ErrorSerializer,
        },
    )
    def get(self, request):
        lat_origen = request.query_params.get("lat_origen")
        lon_origen = request.query_params.get("lon_origen")
        lat_destino = request.query_params.get("lat_destino")
        lon_destino = request.query_params.get("lon_destino")

        if not all([lat_origen, lon_origen, lat_destino, lon_destino]):
            return Response(
                {"error": "Faltan coordenadas de origen o destino"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            lat_o = float(lat_origen)
            lon_o = float(lon_origen)
            lat_d = float(lat_destino)
            lon_d = float(lon_destino)
        except ValueError:
            return Response(
                {"error": "Coordenadas inválidas"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        radio_caminata_m = 600
        paradas_cerca_origen = []
        paradas_cerca_destino = []

        for parada in Parada.objects.all():
            dist_origen = calcular_distancia_metros(
                lat_o, lon_o, parada.latitud, parada.longitud
            )
            if dist_origen <= radio_caminata_m:
                paradas_cerca_origen.append((parada, dist_origen))

            dist_destino = calcular_distancia_metros(
                lat_d, lon_d, parada.latitud, parada.longitud
            )
            if dist_destino <= radio_caminata_m:
                paradas_cerca_destino.append((parada, dist_destino))

        if not paradas_cerca_origen or not paradas_cerca_destino:
            return Response(
                {
                    "opciones": [],
                    "mensaje": "No se encontraron paradas cercanas al origen o al destino dentro del radio de caminata.",
                }
            )

        ids_origen = {parada.id: distancia for parada, distancia in paradas_cerca_origen}
        ids_destino = {
            parada.id: distancia for parada, distancia in paradas_cerca_destino
        }

        candidatos_rp = (
            RutaParada.objects.filter(
                parada_id__in=(set(ids_origen.keys()) | set(ids_destino.keys()))
            )
            .values_list("variante_id", flat=True)
            .distinct()
        )

        rps_por_variante = {}
        ruta_paradas = (
            RutaParada.objects.select_related(
                "variante", "variante__linea", "parada"
            )
            .filter(variante_id__in=candidatos_rp)
            .order_by("variante_id", "orden")
        )

        for ruta_parada in ruta_paradas:
            rps_por_variante.setdefault(ruta_parada.variante_id, []).append(
                ruta_parada
            )

        opciones = []
        for ruta in rps_por_variante.values():
            origenes_en_ruta = [
                rp for rp in ruta if rp.parada_id in ids_origen
            ]
            destinos_en_ruta = [
                rp for rp in ruta if rp.parada_id in ids_destino
            ]

            for rp_o in origenes_en_ruta:
                for rp_d in destinos_en_ruta:
                    if rp_d.orden <= rp_o.orden:
                        continue

                    tramo_rps = [
                        rp
                        for rp in ruta
                        if rp_o.orden <= rp.orden <= rp_d.orden
                    ]
                    coordenadas_ruta = [
                        [float(rp.parada.latitud), float(rp.parada.longitud)]
                        for rp in tramo_rps
                    ]
                    paradas_tramo = [
                        {
                            "id": rp.parada.id,
                            "nombre": rp.parada.nombre,
                            "referencia": _obtener_referencia_parada(rp.parada),
                            "orden": rp.orden,
                            "lat": float(rp.parada.latitud),
                            "lon": float(rp.parada.longitud),
                        }
                        for rp in tramo_rps
                    ]

                    paradas_intermedias = rp_d.orden - rp_o.orden
                    caminata_total = round(
                        ids_origen[rp_o.parada_id] + ids_destino[rp_d.parada_id], 1
                    )
                    minutos_estimados = max(5, paradas_intermedias * 3)

                    variante = rp_o.variante
                    linea = variante.linea

                    opciones.append(
                        {
                            "linea_codigo": getattr(linea, "codigo", "")
                            or getattr(linea, "numero", str(linea.id)),
                            "linea_nombre": linea.nombre,
                            "variante_nombre": str(variante),
                            "sentido": getattr(variante, "sentido", "")
                            or getattr(variante, "nombre", ""),
                            "parada_subida": {
                                "id": rp_o.parada.id,
                                "nombre": rp_o.parada.nombre,
                                "referencia": _obtener_referencia_parada(
                                    rp_o.parada
                                ),
                                "lat": float(rp_o.parada.latitud),
                                "lon": float(rp_o.parada.longitud),
                                "caminata_m": ids_origen[rp_o.parada_id],
                            },
                            "parada_bajada": {
                                "id": rp_d.parada.id,
                                "nombre": rp_d.parada.nombre,
                                "referencia": _obtener_referencia_parada(
                                    rp_d.parada
                                ),
                                "lat": float(rp_d.parada.latitud),
                                "lon": float(rp_d.parada.longitud),
                                "caminata_m": ids_destino[rp_d.parada_id],
                            },
                            "paradas_recorrido": paradas_intermedias,
                            "caminata_total_m": caminata_total,
                            "minutos_estimados": minutos_estimados,
                            "coordenadas_ruta": coordenadas_ruta,
                            "paradas_tramo": paradas_tramo,
                        }
                    )

        opciones.sort(
            key=lambda item: (
                item["caminata_total_m"],
                item["paradas_recorrido"],
            )
        )

        return Response({"total": len(opciones), "opciones": opciones[:5]})
