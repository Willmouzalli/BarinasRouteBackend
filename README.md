### BarinasRoute - Plataforma de Gestión de Movilidad Urbana

**Asignatura:** Desarrollo de Aplicaciones I  

**Estudiante:** Edgarlyn Parra 

**Sección:** FS-01

**Profesor:** Rafael Barrios  

---

### Metodología de Desarrollo en V (Ciclo de Vida y Estrategia de Pruebas)

La metodología en V es un modelo de desarrollo secuencial donde cada fase de diseño y especificación (rama descendente) se corresponde directamente con un nivel de pruebas (rama ascendente), teniendo a la codificación como el punto de inflexión.

```markdown


```text
[ Análisis de Requisitos ]  ---------------------------->  [ Pruebas de Aceptación ]
          \                                                               /
   [ Análisis del Sistema ]  --------------------------->  [ Pruebas de Sistema ]
             \                                                           /
      [ Diseño de Software ]  -------------------------->  [ Pruebas de Integración ]
                \                                                        /
         [ Diseño de Módulos ]  ------------------------>  [ Pruebas Unitarias ]
                   \                                                    /
                    -------------> [ CODIFICACIÓN ] <-----

```
### 1. Análisis de Requisitos (Requirement Gathering)
Fase inicial donde se identificaron las necesidades del usuario. Se documentan los requerimientos funcionales, historias de usuario y la matriz de trazabilidad. Su fase de prueba asociada son las Pruebas de Aceptación, encargadas de confirmar que el sistema resuelva los problemas existentes.

Se abordó la desinformación en el transporte de Barinas mediante historias de usuario: consulta de paradas por referencias populares y reporte de incidencias viales. La prueba de aceptación verifica que el ciudadano encuentre opciones de ruta hacia puntos clave (como el Razetti o la UNELLEZ) de forma intuitiva.

### 2. Análisis del Sistema (System Analysis)

Traducción de los requisitos del usuario a especificaciones técnicas y operativas del software, definiendo límites del sistema, casos de uso y diagramas de flujo. Se vincula con las Pruebas del Sistema, las cuales validan el comportamiento global de la aplicación de extremo a extremo.

En BarinasRoute Se delimitaron las reglas funcionales: radio máximo de 1.2 km para paradas cercanas (fórmula de Haversine) y flujo de estados del reporte (pendiente, aprobado, rechazado). La prueba de sistema comprueba el flujo global: reporte en mapa, aprobación en Django Admin y visualización pública de la alerta.   

### 3. Diseño de Software / Arquitectura (Software Design)

Definición de la arquitectura tecnológica general: estructura modular desacoplada con backend en Django / Django REST Framework (DRF), persistencia en base de datos relacional y frontend interactivo desarrollado en Vite.js con Leaflet.js. Se asocia con las Pruebas de Integración, destinadas a comprobar la comunicación correcta entre el cliente web y la API REST. En BarinasRoute, el frontend modular (`api.js`, `mapa.js`, `main.js` y `style.css`) consume de forma asíncrona mediante `fetch` los endpoints JSON (`/api/lineas/`, `/api/variantes/`, `/api/paradas/`, `/api/puntos-interes/` y `/api/incidentes/`), verificando mediante pruebas el trazado de rutas en el mapa, el cálculo de paradas cercanas, la geolocalización GPS y el envío de reportes e incidentes sin bloqueos de CORS ni errores de validación[cite: 6].

### 4. Diseño de Módulos (Module Design)

Se refiere a la especificación técnica de bajo nivel de las clases, funciones, esquemas de tablas y algoritmos internos, cuya exactitud aislada se comprueba a través de las Pruebas Unitarias; en BarinasRoute, implicó estructurar las entidades del ORM (`Linea`, `Variante`, `Parada`, `RutaParada`, `PuntoInteres` e `Incidente`) con coordenadas geoespaciales precisas (latitud y longitud), definir los serializadores y enrutamiento REST en Django, y programar en el cliente el cálculo matemático de distancias mediante la fórmula de Haversine para sugerir paradas cercanas a puntos emblemáticos y a la ubicación GPS del usuario[cite: 6].

### Punto de Inflexión: Codificación (Coding)

Es la fase práctica donde las especificaciones teóricas de diseño se traducen en código fuente limpio bajo control de versiones; en BarinasRoute, representó la implementación de la API REST en Python 3 sobre Django, la construcción de la interfaz interactiva en Vite.js con Leaflet.js (panel lateral con pestañas, catálogos dinámicos y formularios de participación ciudadana), la automatización del esquema mediante migraciones de base de datos, la carga de datos iniciales y el rastreo de cambios en Git[cite: 6].

---

## Despliegue Local con Docker

### 1. Clonar el repositorio

```bash
git clone https://github.com/Joiset/proyecto_web_BarinasRoute.git
cd proyecto_web_BarinasRoute
```

### 2. Instalar dependencias del frontend (Vite.js)

```bash
cd frontend
npm install
cd ..
```

### 3. Construir la imagen del proyecto

```bash
docker compose build
```

### 4. Ejecutar migraciones y cargar datos iniciales

```bash
docker compose run --rm web python manage.py migrate
docker compose run --rm web python manage.py shell -c "import sembrar_datos"
```

### 5. Crear usuario administrador

```bash
docker compose run --rm web python manage.py createsuperuser
```

### 6. Iniciar el servidor backend (Django REST API)

```bash
docker compose up
```

Disponible en: http://localhost:8000

### 7. Iniciar el servidor frontend (Vite.js + Leaflet)

En una segunda terminal, ejecuta:

```bash
cd frontend
npm run dev
```

Disponible en: http://localhost:5173