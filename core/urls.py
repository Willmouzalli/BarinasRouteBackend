from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('api/buscar/', views.api_buscar_ruta, name='api_buscar_ruta'),
    path('api/reportar/', views.api_crear_reporte, name='api_crear_reporte'),
    path('api/reportes-activos/', views.api_reportes_activos, name='api_reportes_activos'),
    path('api/paradas-cercanas/', views.api_paradas_cercanas, name='api_paradas_cercanas'),
    path('api/recomendar-rutas/', views.api_recomendar_rutas, name='api_recomendar_rutas'),
    path('api/sugerir-lugar/', views.api_sugerir_lugar, name='api_sugerir_lugar'),
]