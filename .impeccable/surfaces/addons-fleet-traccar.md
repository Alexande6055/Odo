---
version: 1
slug: "addons-fleet-traccar"
primary_target: "addons/fleet_traccar"
related_targets: ["Tracar_Odoo/microsistema-ruta-vehiculo","traccar-client"]
---

# Surface brief: Front de Transporte UTA (Odoo + mapa + editor + móvil)

Scope and mode: Operate. Surfaces: pantallas Odoo del módulo fleet_traccar (panel de inicio nuevo, recorridos, rutas, incidencias, vehículos, indicadores), mapa React (:3050, incrustable en iframe), editor de rutas, cliente Flutter.
Audience/job: coordinador de transporte (operación diaria) y docente/evaluadores (defensa). Saber dónde está cada bus, si cumple, qué falló y qué tan confiable es el sistema.
Constraints: Odoo 16 estándar (no romper módulos ni datos), español, datos simulados marcados, sin credenciales en el código.
Unresolved: Flutter sin SDK local (no compilable aquí).

## Direction contract

THESIS: Un panel de flota claro, hecho para decidir si el servicio cumple: horario real contra programado, estado por parada y confiabilidad del GPS, en lugar de un visor de puntos en un mapa. Rechaza el tablero oscuro genérico de "monitoreo GPS" y el formulario de Odoo sin organizar.

OWN-WORLD: Base clara y fría de Odoo 16 (fondo #F6F8FA, tarjetas blancas con borde fino y radio 10 px, barra lateral clara). Acento azul UTA #1B4F9C solo para acción primaria y selección; el rojo UTA queda en la insignia. Semáforo fijo en todo el producto: verde a tiempo, ámbar retraso, rojo parada omitida; la desviación de ruta tiene color y icono propios (violeta). Tipografía de sistema (la misma de Odoo) con números tabulares; en la tabla operativa los horarios van grandes, estilo pizarra de salidas. Mapa claro de calles reales de Ambato, marcadores de bus y parada; coordenadas solo en el detalle del vehículo. Barra lineal tipo metro: una línea con estaciones (paradas), progreso y estado por parada.

STORY: El visitante entiende en segundos cómo va el servicio (puntualidad, retraso promedio, paradas cumplidas, desvíos, incidencias, y confiabilidad del GPS con tendencia), ve qué buses están en curso y dónde, abre una ruta y sigue su progreso por paradas, y baja de un indicador a los registros que lo originan.

FIRST VIEWPORT: Panel de inicio de Odoo: barra lateral clara a la izquierda; arriba dos filas de tarjetas KPI (servicio: puntualidad %, retraso promedio, paradas cumplidas %, desviaciones, incidencias; GPS: posiciones válidas %, última posición recibida, huecos/saltos) con tendencia; centro-izquierda mapa real de Ambato con buses y paradas; derecha buses en curso con su barra de paradas tipo metro; debajo la tabla operativa de recorridos del día (Ruta, Bus, Programada, Real, Retraso, Estado, Desvío). Acción primaria: abrir un recorrido o ruta desde la tabla.

FORM: Pinned by the user: "Panel de flota híbrido sobre base clara y limpia, coherente con Odoo 16 ... tabla operativa estilo pizarra de horarios ... barra esquemática lineal tipo metro en el detalle de cada ruta". seed: none (pinned)

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance.
