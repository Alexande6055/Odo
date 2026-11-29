# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
- **Coordinador de transporte de la UTA** (Universidad Técnica de Ambato): opera el servicio a diario. Quiere saber de un vistazo dónde está cada bus, qué ruta hace, si cumple horarios, qué incumplimientos hubo y qué tan bien va el servicio. Trabaja en escritorio, también consulta desde el celular.
- **Docente y evaluadores en la defensa del proyecto** (Gestión de Calidad del Software): miran una demostración en vivo. Necesitan ver el sistema completo en pocos clics: registro de vehículo, asignación de ruta, posiciones, historial de recorridos, indicadores calculados y un caso de cumplimiento y otro de incumplimiento.
- Conductores (usan el cliente móvil Traccar Client para enviar su posición GPS). Estudiantes consultando buses: no confirmado como audiencia de este rediseño.

## Product Purpose
Sistema de monitoreo y evaluación de rutas de transporte universitario sobre Odoo 16 + Traccar. Administra vehículos, rutas, paradas y recorridos; recibe posiciones GPS; detecta automáticamente retrasos, paradas omitidas, desvíos y pérdidas de señal; y calcula 8 métricas de transporte y 4 de calidad de software. Éxito = responder a simple vista: ¿dónde está el bus?, ¿qué ruta hace?, ¿qué paradas visitó?, ¿cumple el horario?, ¿cuánto retraso acumula?, ¿se desvió?, ¿qué tan confiable es el sistema?

## Positioning
A diferencia de un visor GPS genérico, mide *cumplimiento*: compara cada recorrido real contra horarios, paradas y trazado programados y convierte la diferencia en incidencias e indicadores verificables a partir de datos almacenados (nunca valores estáticos).

## Operating Context
Odoo 16 (Docker) con módulo propio `fleet_traccar` (menú "Transporte Universitario"); Traccar Server recibe posiciones; micro-sistema de mapa React + Express (puerto 3050, también incrustado en iframes dentro de Odoo); editor de trazado de rutas servido por un controlador de Odoo; cliente móvil Flutter (fork de Traccar Client). Ciudad de pruebas: Ambato, Ecuador. Zona horaria America/Guayaquil. Idioma: español (es_EC).

## Capabilities and Constraints
- Alcance confirmado del rediseño: pantallas de Odoo del módulo (menús, listas, formularios, vistas), mapa en vivo/recorridos (React), editor de rutas con mapa, cliente móvil Flutter, y un **panel de inicio nuevo en Odoo** (KPIs en vivo, buses en curso, incidencias recientes, accesos rápidos).
- Restricciones: no romper datos ni lógica existentes; el módulo debe seguir instalándose/actualizándose en Odoo 16; la API y las métricas no cambian; los datos de demostración están marcados "[DATO SIMULADO]" y el enunciado exige identificar los simulados.
- Sin SDK de Flutter disponible en el entorno de trabajo: el cliente móvil no puede compilarse aquí.
- Credenciales de Traccar: nunca deben quedar escritas en el código fuente del front.
- Terminología fija: Recorrido, Ruta, Parada / Punto de control, Incidencia, Cumplimiento, Puntualidad, Retraso, Desviación.

## Brand Commitments
Identidad institucional UTA ya presente en el módulo (insignia "UTA", ícono del módulo en `addons/fleet_traccar/static/description/icon.png`). Sin guía de marca más detallada confirmada.

## Evidence on Hand
- Enunciado: `proyectoFinal_GC.pdf`; plan de cumplimiento: `CHECKLIST_PROYECTO_FINAL.md`.
- Datos de demostración (simulados) en la base `proyecto_transporte`: 3 rutas reales de Ambato, 5 buses, ~360 recorridos con 22 mil puntos GPS, ~680 incidencias detectadas por el motor, 13 resúmenes de métricas. No hay usuarios, testimonios ni cifras reales de operación.

## Product Principles
1. Mostrar cumplimiento, no solo ubicación: cada pantalla ayuda a decidir si el servicio va bien.
2. De la pregunta a la respuesta en un clic: ubicación, ruta, paradas, retraso y desvío visibles sin navegar.
3. Todo número es verificable: se puede llegar desde el indicador hasta los registros que lo originan.
4. Los datos simulados nunca se hacen pasar por reales.
5. Una sola forma de hacer cada cosa en todo el producto (mapa, listas, formularios, estados).

## Accessibility & Inclusion
Español. Contraste legible en pantalla de proyector (defensa) y bajo luz solar en el celular. Teclado y lectores: estándares web habituales; sin requisito formal adicional confirmado.
