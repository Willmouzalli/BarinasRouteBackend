from django.contrib import admin
from .models import PuntoInteres, Parada, Linea, Variante, RutaParada, ReporteIncidente


# --- ACCIONES PERSONALIZADAS DE GESTIÓN VIAL ---
@admin.action(description="Aprobar reportes seleccionados (Publicar en mapa)")
def aprobar_reportes(modeladmin, request, queryset):
    queryset.update(estado='validado')


@admin.action(description="Rechazar reportes seleccionados")
def rechazar_reportes(modeladmin, request, queryset):
    queryset.update(estado='rechazado')


@admin.action(description="Marcar reportes como resueltos/finalizados")
def resolver_reportes(modeladmin, request, queryset):
    queryset.update(estado='resuelto')


# --- ADMINISTRACIÓN DE MODELOS ---
@admin.register(PuntoInteres)
class PuntoInteresAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'categoria', 'estado', 'latitud', 'longitud')
    list_filter = ('estado', 'categoria')
    search_fields = ('nombre', 'descripcion')
    list_editable = ('estado',)
    actions = ['aprobar_lugares', 'rechazar_lugares']

    @admin.action(description='Marcar seleccionados como Aprobado')
    def aprobar_lugares(self, request, queryset):
        queryset.update(estado='aprobado')

    @admin.action(description='Marcar seleccionados como Rechazado')
    def rechazar_lugares(self, request, queryset):
        queryset.update(estado='rechazado')


@admin.register(Parada)
class ParadaAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'referencia_popular', 'latitud', 'longitud')
    search_fields = ('nombre', 'referencia_popular')


class RutaParadaInline(admin.TabularInline):
    model = RutaParada
    extra = 1


@admin.register(Variante)
class VarianteAdmin(admin.ModelAdmin):
    list_display = ('linea', 'nombre', 'sentido', 'tiempo_estimado_min')
    list_filter = ('sentido', 'linea')
    inlines = [RutaParadaInline]


@admin.register(Linea)
class LineaAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'tarifa', 'activo')
    list_filter = ('activo',)
    search_fields = ('codigo', 'nombre')


@admin.register(ReporteIncidente)
class ReporteIncidenteAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'tipo', 'estado')
    list_filter = ('estado', 'tipo')
    search_fields = ('titulo', 'descripcion')
    actions = [aprobar_reportes, rechazar_reportes, resolver_reportes]