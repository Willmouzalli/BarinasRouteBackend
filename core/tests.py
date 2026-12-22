from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import (
    Linea,
    Parada,
    PuntoInteres,
    ReporteIncidente,
    RutaParada,
    Variante,
)

PASSWORD = "ClaveSegura2026!"


class BaseAPITestCase(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()


@override_settings(SECURE_SSL_REDIRECT=False)
class IncidentesAPITests(BaseAPITestCase):
    def test_public_list_only_approved_reports_with_coordinates(self):
        ReporteIncidente.objects.create(
            tipo="tranca",
            titulo="Aprobado",
            descripcion="visible",
            estado="aprobado",
            latitud=8.6,
            longitud=-70.2,
        )
        ReporteIncidente.objects.create(
            tipo="tranca",
            titulo="Pendiente",
            descripcion="oculto",
            estado="pendiente",
            latitud=8.6,
            longitud=-70.2,
        )
        ReporteIncidente.objects.create(
            tipo="tranca",
            titulo="Sin coords",
            descripcion="aprobado sin coords",
            estado="aprobado",
        )

        response = self.client.get("/api/incidentes/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["titulo"] for item in response.json()], ["Aprobado"])

    def test_anonymous_create_sets_pendiente_and_no_user(self):
        response = self.client.post(
            "/api/incidentes/",
            {
                "tipo": "tranca",
                "titulo": "Calle cerrada",
                "descripcion": "Sin paso",
                "latitud": "8.600000",
                "longitud": "-70.200000",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["estado"], "pendiente")
        self.assertIsNone(response.json()["usuario"])
        reporte = ReporteIncidente.objects.get(titulo="Calle cerrada")
        self.assertEqual(reporte.estado, "pendiente")
        self.assertIsNone(reporte.usuario)

    def test_authenticated_nonstaff_can_create_but_not_moderate(self):
        user = User.objects.create_user(username="ciudadano", password=PASSWORD)
        reporte = ReporteIncidente.objects.create(
            tipo="tranca",
            titulo="Pendiente",
            descripcion="x",
            estado="pendiente",
            latitud=8.6,
            longitud=-70.2,
        )
        self.client.force_authenticate(user=user)

        created = self.client.post(
            "/api/incidentes/",
            {
                "tipo": "retraso",
                "titulo": "Sin unidades",
                "descripcion": "Esperando",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["estado"], "pendiente")
        self.assertEqual(created.json()["usuario"], user.id)

        moderar = self.client.patch(
            f"/api/incidentes/{reporte.id}/moderar/",
            {"estado": "aprobado"},
            format="json",
        )
        self.assertEqual(moderar.status_code, 403)

        lote = self.client.post(
            "/api/incidentes/moderar-lote/",
            {"ids": [reporte.id], "estado": "aprobado"},
            format="json",
        )
        self.assertEqual(lote.status_code, 403)

    def test_staff_can_moderate_single_and_bulk(self):
        staff = User.objects.create_user(
            username="gestor", password=PASSWORD, is_staff=True
        )
        uno = ReporteIncidente.objects.create(
            tipo="tranca", titulo="Uno", descripcion="x", estado="pendiente"
        )
        dos = ReporteIncidente.objects.create(
            tipo="tranca", titulo="Dos", descripcion="x", estado="pendiente"
        )
        tres = ReporteIncidente.objects.create(
            tipo="tranca", titulo="Tres", descripcion="x", estado="pendiente"
        )
        self.client.force_authenticate(user=staff)

        single = self.client.patch(
            f"/api/incidentes/{uno.id}/moderar/",
            {"estado": "aprobado"},
            format="json",
        )
        self.assertEqual(single.status_code, 200)
        self.assertEqual(single.json()["estado"], "aprobado")

        bulk = self.client.post(
            "/api/incidentes/moderar-lote/",
            {"ids": [dos.id, tres.id], "estado": "rechazado"},
            format="json",
        )
        self.assertEqual(bulk.status_code, 200)
        self.assertEqual(bulk.json()["actualizados"], 2)
        dos.refresh_from_db()
        tres.refresh_from_db()
        self.assertEqual(dos.estado, "rechazado")
        self.assertEqual(tres.estado, "rechazado")

        invalid = self.client.patch(
            f"/api/incidentes/{uno.id}/moderar/",
            {"estado": "otro"},
            format="json",
        )
        self.assertEqual(invalid.status_code, 400)

    def test_staff_can_see_pending_reports(self):
        staff = User.objects.create_user(
            username="gestor_lista", password=PASSWORD, is_staff=True
        )
        ReporteIncidente.objects.create(
            tipo="tranca", titulo="Pendiente", descripcion="x", estado="pendiente"
        )
        self.client.force_authenticate(user=staff)

        response = self.client.get("/api/incidentes/?estado=pendiente")

        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["titulo"] for item in response.json()], ["Pendiente"])

    def test_legacy_json_and_html_routes_were_removed(self):
        self.assertEqual(self.client.get("/").status_code, 404)
        self.assertEqual(self.client.get("/api/reportes-activos/").status_code, 404)
        self.assertEqual(
            self.client.post("/api/reportar/", {}, format="json").status_code, 404
        )
        self.assertEqual(
            self.client.post("/api/sugerir-lugar/", {}, format="json").status_code, 404
        )


@override_settings(SECURE_SSL_REDIRECT=False)
class PuntosInteresAPITests(BaseAPITestCase):
    def test_anonymous_suggestion_is_pendiente_and_hidden_from_public(self):
        response = self.client.post(
            "/api/puntos-interes/",
            {
                "nombre": "Plaza nueva",
                "categoria": "interes_general",
                "descripcion": "Propuesta",
                "latitud": "8.610000",
                "longitud": "-70.210000",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["estado"], "pendiente")
        self.assertEqual(self.client.get("/api/puntos-interes/").json(), [])

    def test_staff_moderates_single_and_bulk(self):
        staff = User.objects.create_user(
            username="gestor_poi", password=PASSWORD, is_staff=True
        )
        uno = PuntoInteres.objects.create(
            nombre="Uno",
            categoria="salud",
            latitud=8.6,
            longitud=-70.2,
            estado="pendiente",
        )
        dos = PuntoInteres.objects.create(
            nombre="Dos",
            categoria="salud",
            latitud=8.6,
            longitud=-70.2,
            estado="pendiente",
        )
        self.client.force_authenticate(user=staff)

        single = self.client.patch(
            f"/api/puntos-interes/{uno.id}/moderar/",
            {"estado": "aprobado"},
            format="json",
        )
        self.assertEqual(single.status_code, 200)
        self.assertEqual(single.json()["estado"], "aprobado")

        bulk = self.client.post(
            "/api/puntos-interes/moderar-lote/",
            {"ids": [dos.id], "estado": "rechazado"},
            format="json",
        )
        self.assertEqual(bulk.status_code, 200)
        dos.refresh_from_db()
        self.assertEqual(dos.estado, "rechazado")

    def test_nonstaff_cannot_moderate(self):
        user = User.objects.create_user(username="ciudadano_poi", password=PASSWORD)
        punto = PuntoInteres.objects.create(
            nombre="Uno",
            categoria="salud",
            latitud=8.6,
            longitud=-70.2,
            estado="pendiente",
        )
        self.client.force_authenticate(user=user)

        response = self.client.patch(
            f"/api/puntos-interes/{punto.id}/moderar/",
            {"estado": "aprobado"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)


@override_settings(SECURE_SSL_REDIRECT=False)
class CatalogosGestionAPITests(BaseAPITestCase):
    def test_staff_can_see_and_filter_inactive_lines(self):
        active = Linea.objects.create(codigo="L01", nombre="Activa", activo=True)
        inactive = Linea.objects.create(codigo="L02", nombre="Inactiva", activo=False)

        public = self.client.get("/api/lineas/")
        self.assertEqual(public.status_code, 200)
        self.assertEqual([item["codigo"] for item in public.json()], ["L01"])

        staff = User.objects.create_user(
            username="gestor_lineas", password=PASSWORD, is_staff=True
        )
        self.client.force_authenticate(user=staff)
        all_lines = self.client.get("/api/lineas/")
        self.assertEqual(
            {item["id"] for item in all_lines.json()}, {active.id, inactive.id}
        )
        filtered = self.client.get("/api/lineas/?activo=false")
        self.assertEqual([item["id"] for item in filtered.json()], [inactive.id])

    def test_only_staff_can_write_catalogs(self):
        user = User.objects.create_user(username="ciudadano_cat", password=PASSWORD)
        self.client.force_authenticate(user=user)
        forbidden = self.client.post(
            "/api/lineas/", {"codigo": "L99", "nombre": "No"}, format="json"
        )
        self.assertEqual(forbidden.status_code, 403)

        staff = User.objects.create_user(
            username="gestor_cat", password=PASSWORD, is_staff=True
        )
        self.client.force_authenticate(user=staff)
        allowed = self.client.post(
            "/api/lineas/", {"codigo": "L98", "nombre": "Sí"}, format="json"
        )
        self.assertEqual(allowed.status_code, 201)

    def test_ruta_parada_crud_and_unique_order(self):
        linea = Linea.objects.create(codigo="L10", nombre="Línea 10")
        variante = Variante.objects.create(
            linea=linea, nombre="Ida", sentido="ida", tiempo_estimado_min=20
        )
        parada_a = Parada.objects.create(
            nombre="A", referencia_popular="Ref A", latitud=8.6, longitud=-70.2
        )
        parada_b = Parada.objects.create(
            nombre="B", referencia_popular="Ref B", latitud=8.601, longitud=-70.2
        )
        self.assertEqual(self.client.get("/api/ruta-paradas/").status_code, 401)

        staff = User.objects.create_user(
            username="gestor_rp", password=PASSWORD, is_staff=True
        )
        self.client.force_authenticate(user=staff)

        created = self.client.post(
            "/api/ruta-paradas/",
            {
                "variante": variante.id,
                "parada_id": parada_a.id,
                "orden": 1,
                "tiempo_desde_inicio_min": 0,
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["parada"]["id"], parada_a.id)

        duplicate = self.client.post(
            "/api/ruta-paradas/",
            {
                "variante": variante.id,
                "parada_id": parada_b.id,
                "orden": 1,
                "tiempo_desde_inicio_min": 5,
            },
            format="json",
        )
        self.assertEqual(duplicate.status_code, 400)
        self.assertIn("orden", duplicate.json())

        second = self.client.post(
            "/api/ruta-paradas/",
            {
                "variante": variante.id,
                "parada_id": parada_b.id,
                "orden": 2,
                "tiempo_desde_inicio_min": 5,
            },
            format="json",
        )
        self.assertEqual(second.status_code, 201)

        listed = self.client.get(f"/api/ruta-paradas/?variante={variante.id}")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([item["orden"] for item in listed.json()], [1, 2])


@override_settings(SECURE_SSL_REDIRECT=False)
class RutasPublicasAPITests(BaseAPITestCase):
    def setUp(self):
        super().setUp()
        self.punto = PuntoInteres.objects.create(
            nombre="UNELLEZ",
            categoria="educacion",
            descripcion="Campus",
            latitud=8.600000,
            longitud=-70.200000,
            estado="aprobado",
        )
        self.parada_origen = Parada.objects.create(
            nombre="Origen",
            referencia_popular="Frente a UNELLEZ",
            latitud=8.600000,
            longitud=-70.200000,
        )
        self.parada_destino = Parada.objects.create(
            nombre="Destino",
            referencia_popular="Esquina",
            latitud=8.603000,
            longitud=-70.200000,
        )
        self.linea = Linea.objects.create(codigo="L20", nombre="Línea 20")
        self.variante = Variante.objects.create(
            linea=self.linea, nombre="Ramal", sentido="ida", tiempo_estimado_min=25
        )
        RutaParada.objects.create(
            variante=self.variante, parada=self.parada_origen, orden=1
        )
        RutaParada.objects.create(
            variante=self.variante, parada=self.parada_destino, orden=2
        )

    def test_buscar_by_query_and_id(self):
        response = self.client.get("/api/buscar/?q=UNELLEZ")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["destino"]["nombre"], "UNELLEZ")
        self.assertEqual(data["alternativas"][0]["linea_codigo"], "L20")

        by_id = self.client.get(f"/api/buscar/?punto_id={self.punto.id}")
        self.assertEqual(by_id.status_code, 200)

        missing = self.client.get("/api/buscar/?q=NoExiste")
        self.assertEqual(missing.status_code, 404)

    def test_paradas_cercanas(self):
        response = self.client.get("/api/paradas-cercanas/?lat=8.6&lon=-70.2")
        self.assertEqual(response.status_code, 200)
        paradas = response.json()["paradas"]
        self.assertEqual(len(paradas), 2)
        self.assertEqual(paradas[0]["nombre"], "Origen")

        missing = self.client.get("/api/paradas-cercanas/?lat=8.6")
        self.assertEqual(missing.status_code, 400)
        invalid = self.client.get("/api/paradas-cercanas/?lat=abc&lon=-70.2")
        self.assertEqual(invalid.status_code, 400)

    def test_recomendar_rutas(self):
        response = self.client.get(
            "/api/recomendar-rutas/",
            {
                "lat_origen": "8.6",
                "lon_origen": "-70.2",
                "lat_destino": "8.603",
                "lon_destino": "-70.2",
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["total"], 1)
        self.assertEqual(len(data["opciones"]), 1)
        opcion = data["opciones"][0]
        self.assertEqual(opcion["linea_codigo"], "L20")
        self.assertEqual(opcion["parada_subida"]["id"], self.parada_origen.id)
        self.assertEqual(opcion["parada_bajada"]["id"], self.parada_destino.id)
        self.assertEqual(len(opcion["coordenadas_ruta"]), 2)

        missing = self.client.get("/api/recomendar-rutas/?lat_origen=8.6")
        self.assertEqual(missing.status_code, 400)
        invalid = self.client.get(
            "/api/recomendar-rutas/?lat_origen=x&lon_origen=-70.2&lat_destino=8.603&lon_destino=-70.2"
        )
        self.assertEqual(invalid.status_code, 400)

        far = self.client.get(
            "/api/recomendar-rutas/?lat_origen=1&lon_origen=1&lat_destino=2&lon_destino=2"
        )
        self.assertEqual(far.status_code, 200)
        self.assertEqual(far.json()["opciones"], [])
        self.assertIn("mensaje", far.json())

    def test_openapi_schema_and_docs(self):
        schema = self.client.get("/api/schema/")
        self.assertEqual(schema.status_code, 200)
        self.assertIn("/api/ruta-paradas/", schema.content.decode())
        docs = self.client.get("/api/docs/")
        self.assertEqual(docs.status_code, 200)


@override_settings(SECURE_SSL_REDIRECT=False)
class ThrottleTests(BaseAPITestCase):
    def test_anonymous_writes_are_throttled(self):
        from unittest.mock import patch

        from core.throttles import AnonWriteThrottle

        payload = {
            "tipo": "tranca",
            "titulo": "Throttle",
            "descripcion": "x",
            "latitud": "8.6",
            "longitud": "-70.2",
        }

        with patch.dict(
            AnonWriteThrottle.THROTTLE_RATES, {"anon_write": "2/min"}
        ):
            first = self.client.post("/api/incidentes/", payload, format="json")
            second = self.client.post("/api/incidentes/", payload, format="json")
            third = self.client.post("/api/incidentes/", payload, format="json")

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(third.status_code, 429)
