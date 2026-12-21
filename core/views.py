import math
import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import PuntoInteres, Parada, Variante, RutaParada, ReporteIncidente
from .utils import calcular_distancia_metros


def _obtener_referencia_parada(parada):
    return (
        getattr(parada, 'referencia_popular', None)
        or getattr(parada, 'referencia', None)
        or getattr(parada, 'descripcion', '')
        or ''
    )


def calcular_distancia_km(lat1, lon1, lat2, lon2):
    """Fórmula de Haversine para calcular distancia en km entre dos coordenadas."""
    R = 6371.0
    dlat = math.radians(float(lat2) - float(lat1))
    dlon = math.radians(float(lon2) - float(lon1))
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(float(lat1)))
        * math.cos(math.radians(float(lat2)))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def home(request):
    """Vista principal con el mapa y la barra de navegación."""
    puntos_qs = PuntoInteres.objects.filter(estado='aprobado')
    puntos_json = [
        {
            'id': p.id,
            'nombre': p.nombre,
            'categoria': p.categoria,
            'categoria_label': p.get_categoria_display(),
            'descripcion': p.descripcion or '',
            'lat': float(p.latitud),
            'lng': float(p.longitud),
        }
        for p in puntos_qs
    ]

    paradas_qs = Parada.objects.all()
    paradas_json = [
        {
            'id': p.id,
            'nombre': p.nombre,
            'referencia': _obtener_referencia_parada(p),
            'lat': float(p.latitud),
            'lng': float(p.longitud),
        }
        for p in paradas_qs
    ]

    return render(request, 'core/home.html', {
        'puntos_interes': puntos_qs,
        'puntos_json': json.dumps(puntos_json),
        'paradas_json': json.dumps(paradas_json),
    })

def dashboard_view(request):
    """Vista del panel de control/dashboard."""
    return render(request, 'core/dashboard.html')


def api_buscar_ruta(request):
    """Endpoint para buscar paradas y líneas cercanas a un destino."""
    query = request.GET.get('q', '').strip()
    punto_id = request.GET.get('punto_id', None)

    destino = None
    if punto_id:
        destino = PuntoInteres.objects.filter(id=punto_id, estado='aprobado').first()
    elif query:
        destino = PuntoInteres.objects.filter(nombre__icontains=query, estado='aprobado').first()

    if not destino:
        return JsonResponse({'error': 'Destino no encontrado en los puntos registrados.'}, status=404)

    todas_paradas = Parada.objects.all()
    paradas_cercanas = []
    for parada in todas_paradas:
        dist = calcular_distancia_km(destino.latitud, destino.longitud, parada.latitud, parada.longitud)
        if dist <= 1.2:
            paradas_cercanas.append({
                'parada': parada,
                'distancia_metros': round(dist * 1000)
            })

    paradas_cercanas.sort(key=lambda x: x['distancia_metros'])

    alternativas = []
    for item in paradas_cercanas:
        parada_obj = item['parada']
        rutas_parada = RutaParada.objects.filter(parada=parada_obj).select_related('variante', 'variante__linea')

        for rp in rutas_parada:
            var = rp.variante
            alternativas.append({
                'linea_codigo': var.linea.codigo,
                'linea_nombre': var.linea.nombre,
                'color': var.linea.color_hex,
                'variante': var.nombre,
                'sentido': var.get_sentido_display(),
                'parada_nombre': parada_obj.nombre,
                'referencia': _obtener_referencia_parada(parada_obj),
                'distancia_caminata': f"{item['distancia_metros']} m",
                'tiempo_estimado': f"~{var.tiempo_estimado_min} min de trayecto",
                'lat': float(parada_obj.latitud),
                'lng': float(parada_obj.longitud)
            })

    return JsonResponse({
        'destino': {
            'nombre': destino.nombre,
            'descripcion': destino.descripcion or '',
            'lat': float(destino.latitud),
            'lng': float(destino.longitud)
        },
        'alternativas': alternativas
    })


@csrf_exempt
def api_crear_reporte(request):
    """Permite guardar un reporte vial registrado directamente desde el mapa."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido.'}, status=405)

    try:
        data = json.loads(request.body)
        titulo = data.get('titulo', '').strip()
        tipo = data.get('tipo', 'tranca')
        descripcion = data.get('descripcion', '').strip()
        latitud = data.get('latitud')
        longitud = data.get('longitud')

        if not titulo or not descripcion:
            return JsonResponse({'error': 'El título/lugar y la descripción son obligatorios.'}, status=400)

        reporte = ReporteIncidente.objects.create(
            usuario=request.user if request.user.is_authenticated else None,
            tipo=tipo,
            titulo=titulo,
            descripcion=descripcion,
            latitud=latitud,
            longitud=longitud,
            estado='pendiente'
        )

        return JsonResponse({
            'mensaje': 'Reporte registrado exitosamente. Se publicará una vez sea validado.',
            'id': reporte.id
        })
    except Exception as e:
        return JsonResponse({'error': f'Error al procesar el reporte: {str(e)}'}, status=500)


def api_reportes_activos(request):
    """Devuelve los incidentes validados que tengan coordenadas para mostrarlos en el mapa."""
    reportes = ReporteIncidente.objects.filter(estado='validado', latitud__isnull=False, longitud__isnull=False)
    data = []
    for r in reportes:
        data.append({
            'id': r.id,
            'tipo': r.get_tipo_display() if hasattr(r, 'get_tipo_display') else r.tipo,
            'titulo': r.titulo,
            'descripcion': r.descripcion,
            'lat': float(r.latitud),
            'lng': float(r.longitud),
        })
    return JsonResponse({'reportes': data})


def api_paradas_cercanas(request):
    lat_usuario = request.GET.get('lat')
    lon_usuario = request.GET.get('lon')

    if not lat_usuario or not lon_usuario:
        return JsonResponse({'error': 'Faltan las coordenadas GPS'}, status=400)

    try:
        lat_u = float(lat_usuario)
        lon_u = float(lon_usuario)
    except ValueError:
        return JsonResponse({'error': 'Coordenadas GPS inválidas'}, status=400)

    paradas_cercanas = []

    for parada in Parada.objects.all():
        distancia = calcular_distancia_metros(
            lat_u, lon_u, parada.latitud, parada.longitud
        )
        if distancia <= 600:
            paradas_cercanas.append({
                'id': parada.id,
                'nombre': parada.nombre,
                'referencia': _obtener_referencia_parada(parada),
                'latitud': float(parada.latitud),
                'longitud': float(parada.longitud),
                'distancia_metros': distancia
            })

    paradas_cercanas.sort(key=lambda x: x['distancia_metros'])

    return JsonResponse({'paradas': paradas_cercanas})


def api_recomendar_rutas(request):
    lat_origen = request.GET.get('lat_origen')
    lon_origen = request.GET.get('lon_origen')
    lat_destino = request.GET.get('lat_destino')
    lon_destino = request.GET.get('lon_destino')

    if not all([lat_origen, lon_origen, lat_destino, lon_destino]):
        return JsonResponse(
            {'error': 'Faltan coordenadas de origen o destino'},
            status=400
        )

    try:
        lat_o = float(lat_origen)
        lon_o = float(lon_origen)
        lat_d = float(lat_destino)
        lon_d = float(lon_destino)
    except ValueError:
        return JsonResponse({'error': 'Coordenadas inválidas'}, status=400)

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
        return JsonResponse({
            'opciones': [],
            'mensaje': 'No se encontraron paradas cercanas al origen o al destino dentro del radio de caminata.'
        })

    ids_origen = {p.id: d for p, d in paradas_cerca_origen}
    ids_destino = {p.id: d for p, d in paradas_cerca_destino}

    candidatos_rp = RutaParada.objects.filter(
        parada_id__in=(set(ids_origen.keys()) | set(ids_destino.keys()))
    ).values_list('variante_id', flat=True).distinct()

    rps_por_variante = {}
    rps = RutaParada.objects.select_related('variante', 'variante__linea', 'parada').filter(
        variante_id__in=candidatos_rp
    ).order_by('variante_id', 'orden')

    for rp in rps:
        rps_por_variante.setdefault(rp.variante_id, []).append(rp)

    opciones = []

    for variante_id, lista_rp in rps_por_variante.items():
        origenes_en_ruta = [rp for rp in lista_rp if rp.parada_id in ids_origen]
        destinos_en_ruta = [rp for rp in lista_rp if rp.parada_id in ids_destino]

        for rp_o in origenes_en_ruta:
            for rp_d in destinos_en_ruta:
                if rp_d.orden > rp_o.orden:
                    tramo_rps = [rp for rp in lista_rp if rp_o.orden <= rp.orden <= rp_d.orden]
                    coordenadas_ruta = [
                        [float(rp.parada.latitud), float(rp.parada.longitud)]
                        for rp in tramo_rps
                    ]

                    paradas_tramo = [
                        {
                            'id': rp.parada.id,
                            'nombre': rp.parada.nombre,
                            'referencia': _obtener_referencia_parada(rp.parada),
                            'orden': rp.orden,
                            'lat': float(rp.parada.latitud),
                            'lon': float(rp.parada.longitud),
                        }
                        for rp in tramo_rps
                    ]

                    paradas_intermedias = rp_d.orden - rp_o.orden
                    caminata_total = round(ids_origen[rp_o.parada_id] + ids_destino[rp_d.parada_id], 1)
                    minutos_estimados = max(5, paradas_intermedias * 3)

                    variante = rp_o.variante
                    linea = variante.linea

                    opciones.append({
                        'linea_codigo': getattr(linea, 'codigo', '') or getattr(linea, 'numero', str(linea.id)),
                        'linea_nombre': linea.nombre,
                        'variante_nombre': str(variante),
                        'sentido': getattr(variante, 'sentido', '') or getattr(variante, 'nombre', ''),
                        'parada_subida': {
                            'id': rp_o.parada.id,
                            'nombre': rp_o.parada.nombre,
                            'referencia': _obtener_referencia_parada(rp_o.parada),
                            'lat': float(rp_o.parada.latitud),
                            'lon': float(rp_o.parada.longitud),
                            'caminata_m': ids_origen[rp_o.parada_id],
                        },
                        'parada_bajada': {
                            'id': rp_d.parada.id,
                            'nombre': rp_d.parada.nombre,
                            'referencia': _obtener_referencia_parada(rp_d.parada),
                            'lat': float(rp_d.parada.latitud),
                            'lon': float(rp_d.parada.longitud),
                            'caminata_m': ids_destino[rp_d.parada_id],
                        },
                        'paradas_recorrido': paradas_intermedias,
                        'caminata_total_m': caminata_total,
                        'minutos_estimados': minutos_estimados,
                        'coordenadas_ruta': coordenadas_ruta,
                        'paradas_tramo': paradas_tramo,
                    })

    opciones.sort(key=lambda x: (x['caminata_total_m'], x['paradas_recorrido']))

    return JsonResponse({
        'total': len(opciones),
        'opciones': opciones[:5]
    })


@csrf_exempt
def api_sugerir_lugar(request):
    """Permite a los usuarios sugerir un nuevo punto de interés o parada para moderación."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Método no permitido.'}, status=405)

    try:
        data = json.loads(request.body)
        nombre = (data.get('nombre') or '').strip()
        categoria = (data.get('categoria') or 'interes_general').strip()
        descripcion = (data.get('descripcion') or '').strip()
        latitud = data.get('latitud')
        longitud = data.get('longitud')

        if not nombre or latitud in (None, '') or longitud in (None, ''):
            return JsonResponse(
                {'error': 'El nombre y las coordenadas (latitud y longitud) son obligatorios.'},
                status=400
            )

        categorias_validas = dict(PuntoInteres.CATEGORIAS).keys()
        if categoria not in categorias_validas:
            categoria = 'interes_general'

        lat_val = float(latitud)
        lng_val = float(longitud)

        lugar = PuntoInteres.objects.create(
            nombre=nombre[:120],
            categoria=categoria,
            descripcion=descripcion[:255] if descripcion else '',
            latitud=lat_val,
            longitud=lng_val,
            estado='pendiente'
        )

        return JsonResponse({
            'mensaje': '¡Gracias! Tu sugerencia fue enviada y quedará visible una vez sea aprobada.',
            'id': lugar.id
        })
    except ValueError:
        return JsonResponse({'error': 'Las coordenadas deben ser números válidos.'}, status=400)
    except Exception as e:
        return JsonResponse({'error': f'Error al guardar la sugerencia: {str(e)}'}, status=500)

    