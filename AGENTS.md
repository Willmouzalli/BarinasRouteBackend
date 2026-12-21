# AGENTS.md — BarinasRouteBackend

## Stack
- Django 4.2 (`requirements.txt` fija `>=4.2,<5.0`) + DRF. El venv local `env/` (ignorado por git) es Python 3.12; el `Dockerfile` usa `python:3.10-slim`.
- Base de datos: `settings.py` usa `DATABASE_URL` (Postgres) si está definida; si no, SQLite local en `BASE_DIR/db.sqlite3`.
- API docs: `/api/schema/` y `/api/docs/` (drf-spectacular). CORS permite `localhost:5173` (Vite) + `CORS_ALLOWED_ORIGINS`. Formularios con Bootstrap 5 vía `crispy-bootstrap5`.
- i18n: `es-ve`, zona horaria `America/Caracas`.

## Comandos
- Local: usar el venv local `env/bin/python` (ignorado por git; instalado con `requirements.txt`):
  - `env/bin/python manage.py runserver`
  - `env/bin/python manage.py migrate`
  - `env/bin/python sembrar_datos.py` — datos semilla idempotentes (`get_or_create`); correr después de migrar.
  - `env/bin/python manage.py test` — tests básicos en `accounts/tests.py` (signal de `Profile`, home autenticado) y `core/tests.py` (reportes activos); no hay linter/CI configurado.
- Docker: `docker compose up` ejecuta `runserver 0.0.0.0:8000` (solo dev); la imagen usa `CMD` con `migrate` + `collectstatic` + `gunicorn config.wsgi:application` en `${PORT:-8000}` (`GUNICORN_WORKERS`, default 2).
- `.env` es obligatorio en local: `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_DEBUG`. `DEBUG` defaultea a `False` y `ALLOWED_HOSTS` a lista vacía.

## Estructura
- `config/`: `settings.py` (settings por env vars, sin default de `SECRET_KEY`) y `urls.py` (ruteo raíz).
- `core/`: dominio (`PuntoInteres`, `Parada`, `Linea`, `Variante`, `RutaParada`, `ReporteIncidente`), `api_views.py` (DRF), `views.py` (endpoints legacy), `permissions.py`, `serializers.py`, `utils.py` (Haversine en metros).
- `accounts/`: auth por sesión + registro. `accounts/signals.py` (conectado en `AccountsConfig.ready()`) crea `Profile`/grupos al crear un usuario; la migración `0002_backfill_profiles` rellena usuarios existentes.
- `templates/`: plantillas globales (`core/home.html` consume los endpoints legacy por `fetch`). `staticfiles/` es salida generada; no editar.

## Dos superficies de API
- DRF en `/api/` (`config/urls.py`): `lineas/`, `variantes/`, `paradas/`, `puntos-interes/`, `incidentes/`. Auth `SessionAuthentication`, default `IsAuthenticatedOrReadOnly`. Los permisos reales están en `core/permissions.py` y exigen `is_staff` para escritura (`Profile.role` NO se usa para autorizar). `estado` es read-only en serializers; flujo de moderación: staff crea como `aprobado`, no-staff crea como `pendiente`, y se modera con `PATCH .../moderar/`.
- Endpoints legacy con `JsonResponse` en `core/views.py`, montados en la raíz vía `core/urls.py`: `/api/buscar/`, `/api/reportar/`, `/api/reportes-activos/`, `/api/paradas-cercanas/`, `/api/recomendar-rutas/`, `/api/sugerir-lugar/`. `/api/reportar/` y `/api/sugerir-lugar/` son `@csrf_exempt`.
- Los únicos estados válidos de `ReporteIncidente` son `pendiente`/`aprobado`/`rechazado`; `api_reportes_activos` y las acciones de `core/admin.py` usan `aprobado`/`rechazado`.

## Reglas de revisión (para `gga`)
`.gga` apunta `RULES_FILE="AGENTS.md"`, así que esta sección son las reglas de review:
- **Seguridad:** rechazar commits con `.env`, claves/tokens o `DEBUG=True` forzado.
- **Modelos:** si se modifica `models.py`, exigir la migración correspondiente en `migrations/`.
- **API:** endpoints nuevos con serializer explícito, permisos acordes y esquema drf-spectacular cuando aplique.
- **Calidad:** marcar imports sin usar, `print()` de depuración y `except: pass`.
- **Dependencias/Docker:** `requirements.txt` solo con dependencias directas compatibles con Python 3.10 (no `pip freeze` crudo); `.dockerignore` debe seguir excluyendo `env/`, `.git/`, `.env`, `db.sqlite3` y `staticfiles/`.
- **No trackear `env/`:** el venv local está ignorado en `.gitignore`; no volver a agregarlo al índice.
