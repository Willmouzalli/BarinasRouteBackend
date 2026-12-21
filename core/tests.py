from django.test import TestCase, override_settings

from .models import ReporteIncidente


@override_settings(SECURE_SSL_REDIRECT=False)
class ReportesActivosTests(TestCase):
    def test_only_aprobado_reports_with_coordinates_are_returned(self):
        ReporteIncidente.objects.create(
            tipo="tranca", titulo="Aprobado", descripcion="visible",
            estado="aprobado", latitud=8.6, longitud=-70.2,
        )
        ReporteIncidente.objects.create(
            tipo="tranca", titulo="Pendiente", descripcion="oculto",
            estado="pendiente", latitud=8.6, longitud=-70.2,
        )
        ReporteIncidente.objects.create(
            tipo="tranca", titulo="Sin coords", descripcion="aprobado sin coords",
            estado="aprobado",
        )

        response = self.client.get("/api/reportes-activos/")

        self.assertEqual(response.status_code, 200)
        data = response.json()["reportes"]
        self.assertEqual([r["titulo"] for r in data], ["Aprobado"])
