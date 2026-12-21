from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class PuntoInteres(models.Model):
    """Sitios emblemáticos y destinos frecuentes de Barinas."""
    CATEGORIAS = [
        ('salud', 'Salud / Hospitales'),
        ('educacion', 'Educación / Universidades'),
        ('comercial', 'Centros Comerciales y Mercados'),
        ('transporte', 'Terminales y Transporte'),
        ('interes_general', 'Plazas y Sitios Públicos'),
    ]

    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('aprobado', 'Aprobado'),
        ('rechazado', 'Rechazado'),
    ]

    nombre = models.CharField(max_length=120, help_text="Ej: UNELLEZ Barinas, Hospital Razetti, CC Cima")
    categoria = models.CharField(max_length=30, choices=CATEGORIAS, default='interes_general')
    descripcion = models.CharField(max_length=255, blank=True, null=True, help_text="Referencia popular o dirección corta")
    latitud = models.DecimalField(max_digits=9, decimal_places=6)
    longitud = models.DecimalField(max_digits=9, decimal_places=6)
    estado = models.CharField(max_length=15, choices=ESTADOS, default='aprobado')

    class Meta:
        verbose_name = "Punto de Interés"
        verbose_name_plural = "Puntos de Interés"
        ordering = ['nombre']

    def __str__(self):
        return f"{self.nombre} ({self.get_estado_display()})"

class Parada(models.Model):
    """Paradas físicas georreferenciadas con toponimia urbana."""
    nombre = models.CharField(max_length=120, help_text="Nombre de la parada")
    referencia_popular = models.CharField(max_length=200, help_text="Ej: Frente a la Farmacia, Pasarela, Esquina del Banco")
    latitud = models.DecimalField(max_digits=9, decimal_places=6)
    longitud = models.DecimalField(max_digits=9, decimal_places=6)

    class Meta:
        verbose_name = "Parada"
        verbose_name_plural = "Paradas"

    def __str__(self):
        return f"{self.nombre} ({self.referencia_popular})"


class Linea(models.Model):
    """Línea u operadora de transporte."""
    nombre = models.CharField(max_length=80, help_text="Ej: Línea 1, Transporte Mixto, Rutas del Llano")
    codigo = models.CharField(max_length=15, unique=True, help_text="Identificador único")
    color_hex = models.CharField(max_length=7, default="#007bff", help_text="Color para la traza del mapa (#HEX)")
    tarifa = models.DecimalField(max_digits=6, decimal_places=2, default=0.00, help_text="Monto de la tarifa oficial")
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Línea de Transporte"
        verbose_name_plural = "Líneas de Transporte"

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class Variante(models.Model):
    """Ramales o bifurcaciones de una línea (Letra A, Letra B, Troncal)."""
    SENTIDOS = [
        ('ida', 'Ida'),
        ('vuelta', 'Vuelta'),
        ('circular', 'Circular'),
    ]

    linea = models.ForeignKey(Linea, on_delete=models.CASCADE, related_name='variantes')
    nombre = models.CharField(max_length=80, help_text="Ej: Letra A (Por Av. Cuatricentenaria), Letra B (Por Av. 23 de Enero)")
    sentido = models.CharField(max_length=10, choices=SENTIDOS, default='ida')
    tiempo_estimado_min = models.PositiveIntegerField(default=45, help_text="Tiempo total de recorrido estimado en minutos")
    paradas = models.ManyToManyField(Parada, through='RutaParada', related_name='variantes')

    class Meta:
        verbose_name = "Variante / Ramal"
        verbose_name_plural = "Variantes / Ramales"

    def __str__(self):
        return f"{self.linea.codigo} - {self.nombre} ({self.get_sentido_display()})"


class RutaParada(models.Model):
    """Secuencia ordenada y tiempos entre paradas de una variante."""
    variante = models.ForeignKey(Variante, on_delete=models.CASCADE)
    parada = models.ForeignKey(Parada, on_delete=models.CASCADE)
    orden = models.PositiveIntegerField(help_text="Posición secuencial en el recorrido (1, 2, 3...)")
    tiempo_desde_inicio_min = models.PositiveIntegerField(default=0, help_text="Minutos acumulados aproximados desde la salida")

    class Meta:
        verbose_name = "Parada en Ruta"
        verbose_name_plural = "Paradas en Ruta"
        ordering = ['variante', 'orden']
        unique_together = ('variante', 'orden')

    def __str__(self):
        return f"{self.variante.nombre} - Parada {self.orden}: {self.parada.nombre}"


class ReporteIncidente(models.Model):
    """Alertas ciudadanas moderadas por Gestores."""
    TIPOS = [
        ('desvio', 'Desvío de Ruta'),
        ('tranca', 'Cierre de Vía / Tranca'),
        ('retraso', 'Retraso Fuerte / Sin Unidades'),
        ('accidente', 'Accidente Vial'),
    ]
    ESTADOS = [
        ('pendiente', 'Pendiente de Revisión'),
        ('aprobado', 'Aprobado y Visible'),
        ('rechazado', 'Rechazado'),
    ]

    usuario = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    linea = models.ForeignKey(Linea, on_delete=models.CASCADE, null=True, blank=True)
    tipo = models.CharField(max_length=20, choices=TIPOS)
    titulo = models.CharField(max_length=120)
    descripcion = models.TextField()
    estado = models.CharField(max_length=15, choices=ESTADOS, default='pendiente')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    latitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, help_text="Latitud del incidente")
    longitud = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True, help_text="Longitud del incidente")

    class Meta:
        verbose_name = "Reporte de Incidente"
        verbose_name_plural = "Reportes de Incidentes"
        ordering = ['-fecha_creacion']

    def __str__(self):
        return f"[{self.get_tipo_display()}] {self.titulo} ({self.get_estado_display()})"