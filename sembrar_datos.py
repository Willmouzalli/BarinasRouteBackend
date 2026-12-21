import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models import PuntoInteres, Parada, Linea, Variante, RutaParada

def poblar():
    # 1. Punto de interés
    razetti, _ = PuntoInteres.objects.get_or_create(
        nombre="Hospital Dr. Luis Razetti",
        defaults={
            "categoria": "salud",
            "descripcion": "Av. Agustín Codazzi, frente a Alto Barinas",
            "latitud": 8.625000,
            "longitud": -70.215000
        }
    )

    unellez, _ = PuntoInteres.objects.get_or_create(
        nombre="UNELLEZ Barinas",
        defaults={
            "categoria": "educacion",
            "descripcion": "Av. 23 de Enero, Campus Universitario",
            "latitud": 8.599200,
            "longitud": -70.228500
        }
    )

    # 2. Paradas estratégicas
    parada_razetti, _ = Parada.objects.get_or_create(
        nombre="Parada Emergencias Razetti",
        defaults={
            "referencia_popular": "Frente a la pasarela peatonal",
            "latitud": 8.624700,
            "longitud": -70.214800
        }
    )

    parada_unellez, _ = Parada.objects.get_or_create(
        nombre="Parada Entrada Principal UNELLEZ",
        defaults={
            "referencia_popular": "Frente al portón de acceso peatonal",
            "latitud": 8.599500,
            "longitud": -70.228000
        }
    )

    # 3. Líneas de transporte
    linea1, _ = Linea.objects.get_or_create(
        codigo="L01",
        defaults={
            "nombre": "Línea 1 (Ruta Urbana)",
            "color_hex": "#0d6efd",
            "tarifa": 15.00,
            "activo": True
        }
    )

    linea3, _ = Linea.objects.get_or_create(
        codigo="L03",
        defaults={
            "nombre": "Línea 3 (Troncal Universitaria)",
            "color_hex": "#198754",
            "tarifa": 15.00,
            "activo": True
        }
    )

    # 4. Variantes
    var_razetti, _ = Variante.objects.get_or_create(
        linea=linea1,
        nombre="Ramal Codazzi - Centro",
        defaults={
            "sentido": "ida",
            "tiempo_estimado_min": 25
        }
    )

    var_unellez, _ = Variante.objects.get_or_create(
        linea=linea3,
        nombre="Troncal 23 de Enero",
        defaults={
            "sentido": "ida",
            "tiempo_estimado_min": 30
        }
    )

    # 5. Asignar paradas a variantes
    RutaParada.objects.get_or_create(variante=var_razetti, parada=parada_razetti, defaults={"orden": 1, "tiempo_desde_inicio_min": 10})
    RutaParada.objects.get_or_create(variante=var_unellez, parada=parada_unellez, defaults={"orden": 1, "tiempo_desde_inicio_min": 15})

    print(">> Datos semilla cargados con éxito.")

if __name__ == '__main__':
    poblar()