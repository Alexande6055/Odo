# Reporte de Pruebas Automatizadas, Caja Negra, Integración y Rendimiento

**Proyecto:** Sistema de Monitoreo y Evaluación de Rutas de Transporte Universitario UTA (Odoo 16 + Traccar)  
**Fecha de ejecución:** 2026-11-30  
**Scripts ejecutados (60 / 60 Aprobados — 100%, Cobertura Real 90.0%):**
- `python3 practicas_calidad/test_suite_completo.py` (**21/21 OK** — Caja Blanca geodésica/sanitización/decimales/horas, Integración y Caja Negra HTTP sobre Traccar `:8082`/`:5055`, Map Bridge `:3050`, Odoo `:8069` y Benchmark Geodésico)
- `docker exec odoo16 python3 /tmp/test_odoo_blackbox_and_perf.py` (**39/39 OK** — Caja Negra, Clases de Equivalencia, Valores Límite, Servicios, Controladores HTTP y Pruebas de Estrés en PostgreSQL con *rollback* transaccional)
- `python3 practicas_calidad/generar_cobertura_sonar.py` (Reporte real Cobertura XML `practicas_calidad/coverage.xml` → **90.0%** en SonarQube)

---

## 1. Matriz Formal de Casos de Prueba (60 / 60 Aprobados — 100%)

### Bloque A — Caja Blanca: Algoritmos Geodésicos, Sanitización de Texto, Decimales y Horas (`CP-01` a `CP-12`)

| ID | Módulo / Capa | Caso de Prueba | Entrada / Escenario | Resultado Esperado | Resultado Obtenido | Estado |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: |
| **CP-01** | `geo_utils` | Distancia Haversine identidad y simetría | Huachi↔Huachi y Huachi↔Ingahurco | `0.0 m`, `d(A,B)==d(B,A)`, rango `2.9–3.5 km` | `0.0 m`, simetría exacta, `~3.03 km` | ✅ PASA |
| **CP-02** | `geo_utils` | Geocerca / radio de proximidad | Punto a `~15 m` vs `>3.000 m` (radio `50 m`) | `True` dentro, `False` fuera | `True` / `False` | ✅ PASA |
| **CP-03** | `geo_utils` | Distancia mínima a corredor de ruta | Punto en Mall de los Andes vs punto desviado | `< 1 m` en ruta, `> 1000 m` fuera | `< 1 m` / `> 1000 m` | ✅ PASA |
| **CP-04** | `geo_utils` | Distancia acumulada de trayecto | 4 paradas consecutivas Ruta 1 | Entre `3.0` y `8.0 km` | `3.024 km` | ✅ PASA |
| **CP-05** | `geo_utils` | Coordenadas corruptas / no numéricas | `lat="abc"` | Lanza `ValueError` | `ValueError` lanzado | ✅ PASA |
| **CP-06** | `geo_utils` | Reglas de retraso y parada omitida | `23` vs `32 min` (tol. `5 min`); `120 m` vs `50 m` | A tiempo / retraso / omitida | Evaluaciones exactas | ✅ PASA |
| **CP-07** | Texto | Normalización de espacios (inicio, fin, múltiples, solo espacios) | `'  Nueva ruta'`, `'Nueva   ruta'`, `'Nueva ruta    '`, `'   \t\n   '` | Recorte y colapso a un espacio; `""` en blanco | `'Nueva ruta'` en los 3 casos y `""` | ✅ PASA |
| **CP-08** | Texto | Preservación de tildes, `ñ/Ñ`, diéresis `ü` y mayúsculas/minúsculas | `'  Ruta Ñandú — Estación   Álamos Ü (MAÑANA)  '` | Limpia espacios sin alterar tildes/mayúsculas | `'Ruta Ñandú — Estación Álamos Ü (MAÑANA)'` | ✅ PASA |
| **CP-09** | Números | Decimales válidos con punto (`.`), coma (`,`) y negativos | `'5.75'`, `'5,75'`, `'-12,35'`, `150` | Conversión exacta a `float` | `5.75`, `5.75`, `-12.35`, `150.0` | ✅ PASA |
| **CP-10** | Números | Rechazo de decimales malformados, `NaN`, `Inf` y booleanos | `'12.3.4'`, `'12,3,4'`, `'abc'`, `''`, `NaN`, `Inf`, `True` | Lanza `ValueError` en todos | `ValueError` en los 7 casos | ✅ PASA |
| **CP-11** | Horas | Fronteras horarias válidas exactas | `'00:00'`, `'08:30'`, `'23:59'` | `0.0`, `8.5`, `23.983` | `0.0`, `8.5`, `23.983` | ✅ PASA |
| **CP-12** | Horas | Rechazo de horas imposibles (`54:90`, `24:00`, `23:60`, negativas) | `'54:90'`, `'24:00'`, `'23:60'`, `'-1:30'`, `'12:99'`, `'ab:cd'`, `'1234'`, `''` | Lanza `ValueError` en todos | `ValueError` en los 8 formatos | ✅ PASA |

### Bloque B — Integración y Caja Negra HTTP entre los 4 Sistemas (`CP-13` a `CP-21`)

| ID | Sistema | Caso de Prueba | Entrada / Escenario | Resultado Esperado | Resultado Obtenido | Estado |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: |
| **CP-13** | Traccar `:8082` | API REST Servidor Traccar activa | `GET http://localhost:8082/api/server` | `HTTP 200` + JSON con `version` | `HTTP 200` con versión | ✅ PASA |
| **CP-14** | Traccar `:8082` | Rechazo de credenciales inválidas (Seguridad) | `GET /api/devices` con Basic Auth inválido | `HTTP 401 Unauthorized` | `HTTP 401` | ✅ PASA |
| **CP-15** | Map Bridge `:3050` | Frontend React 19 y modos embebidos | `GET /`, `/?compact=true`, `/?demo=true` | `HTTP 200` + HTML válido en los 3 modos | `HTTP 200` en los 3 | ✅ PASA |
| **CP-16** | Map Bridge `:3050` | Proxy Express hacia Traccar y control de sesión | `GET :3050/api/server` y `GET :3050/api/devices` | `HTTP 200` público / `HTTP 401` sin sesión | `HTTP 200` / `HTTP 401` | ✅ PASA |
| **CP-17** | Odoo `:8069` | Disponibilidad servidor web Odoo 16 | `GET http://localhost:8069/web/login` | `HTTP 200` | `HTTP 200` | ✅ PASA |
| **CP-18** | Odoo `:8069` | Protección de acceso al editor de rutas | `GET /transport/route/map_editor/1` sin sesión | Redirección a login o `401/403` | Acceso protegido (`200` login / `303`) | ✅ PASA |
| **CP-19** | Traccar `:5055` | Ingesta protocolo GPS OsmAnd válido | `GET :5055/?id=8632940401001&lat=-1.2687&lon=-78.6258&speed=12.5` | Puerto `5055` activo procesa paquete HTTP | Respuesta HTTP válida (`200`/`400`) | ✅ PASA |
| **CP-20** | Traccar `:5055` | OsmAnd rechaza paquete sin IMEI o coordenadas `abc/xyz` | Sin `id` y con `lat=abc&lon=xyz` | `HTTP 400 Bad Request` en ambos | `HTTP 400` / `HTTP 400` | ✅ PASA |
| **CP-21** | Rendimiento | Escalado geodésico puro `100 / 1.000 / 5.000 pts` | Series sintéticas Huachi→Ingahurco | `< 1.000 ms` hasta `5.000 pts` | `0.87 ms` / `7.42 ms` / `38.64 ms` | ✅ PASA |

### Bloque C — Caja Negra, Clases de Equivalencia y Valores Límite sobre Todos los Módulos ORM de Odoo 16 (`CP-22` a `CP-50`)

| ID | Módulo Odoo | Caso de Prueba | Entrada / Escenario | Resultado Esperado | Resultado Obtenido | Estado |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: |
| **CP-22** | Rutas | Sanitización espacios + tildes/`ñ`/mayúsculas + decimales | `code='  QA-R99  '`, `name='  Ruta   Ñandú — Estación Álamos   Ü  '` | Limpia espacios conservando tildes/mayúsculas | `QA-R99` \| `Ruta Ñandú — Estación Álamos Ü` | ✅ PASA |
| **CP-23** | Rutas | Nombre de ruta con solo espacios | `name='   '` | Bloquea con `ValidationError` | Bloqueado con mensaje claro | ✅ PASA |
| **CP-24** | Rutas | Nombre de ruta `> 255` caracteres | `name='A' * 260` | Bloquea (`<= 255` chars) | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-25** | Rutas | Código duplicado incluso con espacios alrededor | `code=' QA-R99 '` | Normaliza y bloquea por restricción SQL `UNIQUE` | `transport_route_code_unique` | ✅ PASA |
| **CP-26** | Rutas | Duración negativa (`-10`) y extrema (`999999 min`) | `estimated_duration = -10` / `999999` | Bloquea (`(0, 1440]` min) | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-27** | Rutas | Tolerancia de desvío negativa (`-50`) o extrema (`999999 m`) | `allowed_deviation_meters = -50` / `999999` | Bloquea (`(0, 50000]` m) | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-28** | Paradas | Valores frontera exactos `lat=-90°`, `lon=180°` + limpieza texto | `'  Parada   Frontera ÁÉÍÓÚ ñ  '`, `-90.0`, `180.0` | Acepta frontera exacta y limpia espacios | `Parada Frontera ÁÉÍÓÚ ñ` | ✅ PASA |
| **CP-29** | Paradas | Nombre de parada solo espacios o `> 255` chars | `'   '` y `'P' * 260` | Bloquea con `ValidationError` | Bloqueado (`<= 255` chars) | ✅ PASA |
| **CP-30** | Paradas | Latitud fuera de frontera (`90.01°`) | `latitude = 90.01` | Bloquea (`[-90, 90]`) | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-31** | Paradas | Longitud fuera de frontera (`-180.01°`) | `longitude = -180.01` | Bloquea (`[-180, 180]`) | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-32** | Paradas | Radio de proximidad extremo (`999999 m`) | `proximity_radius = 999999` | Bloquea (`[1, 5000]` m) | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-33** | Vehículos | Sanitización de espacios en placa e IMEI | `license_plate='  QAT-0001  '`, `gps_imei='  9988776655  '` | Recorta espacios en ambos campos | `QAT-0001` / `9988776655` | ✅ PASA |
| **CP-34** | Vehículos | IMEI con caracteres especiales/corto | `gps_imei = '12@#'` | Bloquea (5–20 alfanuméricos sin espacios) | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-35** | Vehículos | IMEI duplicado y placa `> 32` caracteres | IMEI existente y placa de 40 chars | Bloquea unicidad y longitud máxima | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-36** | Recorridos | Fecha anterior a hoy (`hoy - 1`) | `date = yesterday` | Bloquea viajes en el pasado | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-37** | Recorridos | Hora extrema `54:90` (`55.5 h`) y `24:00` | `scheduled_start_hour = 55.5` y `24.0` | Bloquea (`00:00` a `23:59`) | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-38** | Recorridos | Hora negativa (`-2.5 h`) y `NaN` | `scheduled_start_hour = -2.5` y `float('nan')` | Bloquea con `ValidationError` | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-39** | Recorridos | Llegada igual o anterior a Salida | `10:00 → 10:00` | Bloquea inconsistencia temporal | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-40** | Recorridos | Frontera horaria válida exacta (`00:00 → 23:59`) | `0.0 → 23.9833` | Crea viaje válido sin error | `VIAJE/2026/0050 (00:00 -> 23:59)` | ✅ PASA |
| **CP-41** | Recorridos | Solapamiento de horario del mismo bus | Mismo bus `08:15 → 09:00` sobre `08:00 → 08:30` | Bloquea conflicto de vehículo | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-42** | Recorridos | Finalizar viaje en Borrador (transición inválida) | `action_complete()` sobre `state='draft'` | Bloquea (solo desde `En Curso`) | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-43** | Recorridos | Coordenada GPS duplicada (`trip_id + timestamp`) | Inserción repetida mismo segundo | Bloquea por restricción SQL `UNIQUE` | `transport_trip_point_trip_timestamp_unique` | ✅ PASA |
| **CP-44** | Incidencias | Incidencia sobre viaje en Borrador | `trip.state == 'draft'` | Bloquea (solo `En Curso`/`Completado`) | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-45** | Incidencias | Incidencia válida En Curso + sanitización + severidad Alta | `'  Choque   leve en Av. Cevallos — Señalización  '`, `high` | Guarda limpio y conserva tildes/severidad | `Choque leve en Av. Cevallos — Señalización` | ✅ PASA |
| **CP-46** | Incidencias | Título solo espacios / `> 255` chars y retraso extremo (`99999 min`) | `name='   '`, `delay_minutes=99999` | Bloquea con `ValidationError` | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-47** | Incidencias | Parada de otra ruta distinta a la del recorrido | `stop_id` perteneciente a otra ruta | Bloquea incoherencia ruta-parada | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-48** | Métricas | Rango de fechas invertido (`Hasta < Desde`) | `date_from = mañana`, `date_to = hoy` | Bloquea con `ValidationError` | Bloqueado con `ValidationError` | ✅ PASA |
| **CP-49** | Métricas | Rango sin viajes (división por cero) + sanitización título | `'  Evaluación   Rango Vacío  '`, rango futuro sin viajes | Calcula sin error (`total_trips=0`) y limpia título | `total_trips=0, M1=0.0%` | ✅ PASA |
| **CP-50** | Dashboard | Backend `transport.dashboard.get_data()` + fallback `days=9999` | `get_data(days=30)` y `get_data(days=9999)` | Estructura KPI completa y fallback seguro a `7` días | `period=30, fallback=7, rutas=5` | ✅ PASA |
| **CP-51** | UI Helpers | Línea de paradas, limpieza de prefijos y marco `iframe` | `stop_line_html`, `clean_stop_name`, `map_frame_html`, `without_compact` | HTML válido, limpieza `"2. Parada"` y remoción `?compact` | Validado `100%` | ✅ PASA |
| **CP-52** | UI Presentación | Campos computados de viaje, ruta, parada y vehículo | Lectura de etiquetas, `stop_line_html`, `trip_map_html`, `route_map_html` | Generación sin errores en guardados y registros `new()` | `ok=10/10` | ✅ PASA |
| **CP-53** | Configuración | `action_test_traccar_connection()` en todas sus ramas | URL vacía, `200` sin creds, `200` auth, `401`, `500`, error red | Notificación `success`/`warning` y `UserError` en fallos | Todas las ramas validadas | ✅ PASA |
| **CP-54** | Ctrl. Mapas | `trip_map` y `vehicle_map` + `_decimate` + `_load_path` | Viajes/vehículos existentes, vacíos y `404` | `HTTP 200` con HTML Leaflet y `HTTP 404` en inexistentes | `trip_map` y `vehicle_map` OK | ✅ PASA |
| **CP-55** | Ctrl. Rutas | `map_editor`, `save_coordinates` y `add_stop` | Trazado ida/regreso, creación parada, errores `400`/`404` | Persiste coordenadas/distancias y bloquea faltantes | `map_editor/save/add_stop` OK | ✅ PASA |
| **CP-56** | Vehículos API | Registro Traccar, sincronización, cron y mapas | Dispositivo `200`/`201`, posiciones nudos→km/h, `500`, red | Vincula `device_id`, actualiza vel. y abre mapas | `dev=888, vel=27.78 km/h` | ✅ PASA |
| **CP-57** | Recorridos API | Sync puntos Traccar (con duplicado en lote) y retorno | Lote con `fixTime` repetido + retorno automático + estados | Deduplica en lote sin error SQL y crea viaje retorno | `pts=2, dist=0.93 km` | ✅ PASA |
| **CP-58** | Motor Análisis | Detección simultánea de los 4 incumplimientos | Viaje con retraso leve/medio, omisión, desvío y corte GPS `>10m` | Genera `delay`, `missed_stop`, `route_deviation`, `gps_lost` | 4 tipos + `non_compliant` | ✅ PASA |
| **CP-59** | Geo Utils | Casos borde y resolución automática red Docker | `None`, listas vacías, `localhost:8082` → `172.17.0.1`/`traccar` | Resuelve pasarela/contenedor y rechaza tipos inválidos | `map=http://localhost:3050` | ✅ PASA |
| **CP-60** | Rutas/Incidencias | Acciones de editor de rutas y `onchange` de incidencias | `action_open_route_editor`, `_onchange_trip_id` | Ejecución sin errores y distancia consistente | `dist_km=11.35` | ✅ PASA |

---

## 2. Resultados de Pruebas de Rendimiento y Estrés (100 / 1.000 / 5.000 puntos GPS)

### A. Rendimiento algorítmico puro (`geo_utils.py`)

| Cantidad de Puntos GPS | Cálculo Distancia Total (ms) | Detección de Desvíos (ms) | Tiempo Total Algoritmo (ms) |
| :---: | :---: | :---: | :---: |
| **100** | `0.18 ms` | `0.69 ms` | **`0.87 ms`** |
| **1.000** | `1.31 ms` | `6.11 ms` | **`7.42 ms`** |
| **5.000** | `7.47 ms` | `31.17 ms` | **`38.64 ms`** |

### B. Rendimiento End-to-End en Odoo 16 + PostgreSQL (`Odo-Principal`, polilínea OSRM de 217 vértices)

| Cantidad de Puntos GPS | Inserción ORM/BD (ms) | Análisis de Incidencias (`action_analyze_trip`) | Cálculo 12 Métricas (`action_compute_all_metrics`) | Tiempo Total (ms) |
| :---: | :---: | :---: | :---: | :---: |
| **100** | `10.16 ms` | `36.28 ms` | `6.21 ms` | **`52.65 ms`** |
| **1.000** | `94.71 ms` | `319.20 ms` | `9.12 ms` | **`423.03 ms`** |
| **5.000** | `465.97 ms` | `1.624,00 ms` | `34.72 ms` | **`2.124,69 ms`** |

> **Interpretación (ISO/IEC 25010 — Eficiencia de Desempeño):** El sistema escala de forma lineal ($O(n)$). Un recorrido universitario típico de 30 minutos a 1 punto cada 5 segundos genera ~360 puntos GPS, procesándose completo contra la polilínea real OSRM de 217 vértices en **< 180 ms**; incluso bajo estrés extremo de **5.000 puntos** (más de 6 horas continuas de telemetría y `1.085.000` evaluaciones Haversine), el análisis completo tarda **1,62 s** y el cómputo global de las 12 métricas **34,72 ms**.

---

## 3. Resultados de Análisis Estático con SonarQube (`sonarqube:lts-community` 9.9.8)

- **Proyecto analizado:** `addons/fleet_traccar` (`uta-fleet-traccar-odoo`, Python + JS OWL 2 + SCSS + XML)
- **Dashboard local:** `http://localhost:9000/dashboard?id=uta-fleet-traccar-odoo` (usuario `admin` / `admin`)

| Métrica SonarQube | Escaneo Post-Rediseño | Escaneo Final (60 Pruebas + Cobertura Real) | Calificación |
| :--- | :---: | :---: | :---: |
| **Quality Gate** | `Failed` *(sin cobertura)* | **`Passed (OK)`** | ✅ **Aprobado** |
| **Líneas de Código (`ncloc`)** | `6.874` | **`6.996`** | — |
| **Cobertura de Pruebas (`coverage`)** | `0.0%` | **`90.0%`** (`84.5%` en código nuevo) | ✅ **Óptimo** |
| **Bugs (Fiabilidad)** | `2` *(`ut_theme.scss`)* | **`0`** | **A** (1.0) |
| **Vulnerabilidades (Seguridad)** | `0` | **`0`** | **A** (1.0) |
| **Security Hotspots Revisados** | `0.0%` (`E`) | **`100.0%`** (`4/4` verificados *Safe*) | **A** (1.0) |
| **Mantenibilidad (`sqale_rating`)** | `A` | **`A`** (`50` code smells menores) | **A** (1.0) |
| **Duplicación de Código** | `0.0%` | **`0.0%`** | **Óptimo** |

> **Nota de auditoría:** Todas las condiciones del Quality Gate (Fiabilidad `A`, Seguridad `A`, Mantenibilidad `A`, Cobertura en código nuevo `84.5% >= 80%` y Duplicación `0.0% <= 3%`) aprobaron en **OK**. Los 4 *Security Hotspots* fueron auditados y clasificados como *Safe* (atributo XML de ocultamiento `password="True"` y tráfico interno privado Docker `http://traccar:8082`).

---

## 4. Conectividad Externa mediante Cloudflare Tunnel (`cloudflared`)

- **Servicio Docker:** `traccar-cloudflared` en `Tracar_Odoo/docker-compose.yml` apuntando a `http://traccar:5055`.
- **Verificación externa:** Peticiones OsmAnd enviadas por Internet hacia la URL HTTPS del túnel llegan directamente al puerto `5055` de Traccar sin requerir Wi-Fi local ni IP pública fija.
