---
name: Transporte UTA
description: Panel de flota claro y frio para decidir si el servicio cumple (horario real contra programado, estado por parada, confiabilidad del GPS), sobre Odoo 16.
colors:
  brand-blue: "#1b4f9c"
  brand-blue-weak: "#e8f0fb"
  brand-blue-press: "#164285"
  uta-insignia-red: "#b3262e"
  ok: "#1e9e5a"
  ok-weak: "#e6f6ee"
  ok-ink: "#0f6b3a"
  warn: "#e0a100"
  warn-weak: "#fff5d6"
  warn-ink: "#7a5600"
  bad: "#d64545"
  bad-weak: "#fdeaea"
  bad-ink: "#9b1f1f"
  dev: "#0e7490"
  dev-weak: "#e0f2f7"
  dev-ink: "#0b5566"
  idle: "#8a94a3"
  idle-weak: "#eef1f5"
  ink: "#16202c"
  text: "#2b3644"
  muted: "#5b6776"
  line: "#e3e8ee"
  line-strong: "#cdd5df"
  surface: "#f6f8fa"
  card: "#ffffff"
  hero-border: "#d3e2f6"
  scheduled-grey: "#b9c3d0"
  cancelled-grey: "#dbe1e8"
  route-dim: "#a9b2bf"
  route-1: "#2f6fb8"
  route-2: "#8b5e34"
  route-3: "#6b7a1f"
  route-4: "#b45f06"
  route-5: "#4b5563"
  route-6: "#7c3a3a"
  route-7: "#0f766e"
  route-8: "#a16207"
typography:
  display:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "30px"
    fontWeight: 700
    lineHeight: 1.1
    letterSpacing: "-0.02em"
    fontFeature: "'tnum'"
  headline:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "24px"
    fontWeight: 700
    lineHeight: 1.25
    letterSpacing: "-0.01em"
  title:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "15px"
    fontWeight: 650
    lineHeight: 1.3
  board-time:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "26px"
    fontWeight: 600
    lineHeight: 1.1
    letterSpacing: "-0.02em"
    fontFeature: "'tnum'"
  body:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.4
  label:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "12px"
    fontWeight: 600
    lineHeight: 1.25
  day-percent:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "40px"
    fontWeight: 700
    lineHeight: 1.05
    letterSpacing: "-0.03em"
    fontFeature: "'tnum'"
  empty-label:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "18px"
    fontWeight: 600
    lineHeight: 1.2
  insignia:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "10px"
    fontWeight: 800
    lineHeight: 1.5
    letterSpacing: "0.6px"
  meta:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "11px"
    fontWeight: 600
    lineHeight: 1.25
  control:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "13px"
    fontWeight: 600
    lineHeight: 1.3
  sub-value:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "16px"
    fontWeight: 700
    lineHeight: 1.3
  stat-value:
    fontFamily: "-apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif"
    fontSize: "22px"
    fontWeight: 650
    lineHeight: 1.25
    fontFeature: "'tnum'"
rounded:
  hero: "14px"
  xs: "2px"
  badge: "4px"
  sm: "6px"
  md: "8px"
  card: "10px"
  panel: "12px"
  pill: "999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "24px"
components:
  hero-band:
    backgroundColor: "{colors.brand-blue-weak}"
    textColor: "{colors.ink}"
    rounded: "{rounded.hero}"
    padding: "18px 20px 16px"
  filter-chip:
    backgroundColor: "{colors.card}"
    textColor: "{colors.text}"
    rounded: "{rounded.pill}"
    height: "28px"
    padding: "0 12px"
  filter-chip-active:
    backgroundColor: "{colors.brand-blue}"
    textColor: "{colors.card}"
  cluster:
    backgroundColor: "{colors.brand-blue}"
    textColor: "{colors.card}"
    rounded: "{rounded.pill}"
    size: "38px"
  kpi-card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.card}"
    padding: "14px 16px"
  chip-ok:
    backgroundColor: "{colors.ok-weak}"
    textColor: "{colors.ok-ink}"
    rounded: "{rounded.pill}"
    height: "22px"
    padding: "0 9px"
  chip-warn:
    backgroundColor: "{colors.warn-weak}"
    textColor: "{colors.warn-ink}"
    rounded: "{rounded.pill}"
    height: "22px"
    padding: "0 9px"
  chip-bad:
    backgroundColor: "{colors.bad-weak}"
    textColor: "{colors.bad-ink}"
    rounded: "{rounded.pill}"
    height: "22px"
    padding: "0 9px"
  chip-dev:
    backgroundColor: "{colors.dev-weak}"
    textColor: "{colors.dev-ink}"
    rounded: "{rounded.pill}"
    height: "22px"
    padding: "0 9px"
  chip-live:
    backgroundColor: "{colors.brand-blue-weak}"
    textColor: "{colors.brand-blue}"
    rounded: "{rounded.pill}"
    height: "22px"
    padding: "0 9px"
  chip-idle:
    backgroundColor: "{colors.idle-weak}"
    textColor: "{colors.muted}"
    rounded: "{rounded.pill}"
    height: "22px"
    padding: "0 9px"
  button-primary:
    backgroundColor: "{colors.brand-blue}"
    textColor: "{colors.card}"
    rounded: "{rounded.md}"
    height: "34px"
    padding: "0 14px"
  button-primary-hover:
    backgroundColor: "{colors.brand-blue-press}"
  button-secondary:
    backgroundColor: "{colors.card}"
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
    height: "34px"
    padding: "0 14px"
  stat-tile:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.card}"
    padding: "10px 14px"
  segmented-control:
    backgroundColor: "{colors.idle-weak}"
    textColor: "{colors.muted}"
    rounded: "{rounded.md}"
    padding: "3px"
  panel:
    backgroundColor: "{colors.card}"
    textColor: "{colors.text}"
    rounded: "{rounded.panel}"
---

# Design System: Transporte UTA

## Overview

**Creative North Star: "La Pizarra de Salidas"**

Un panel de operaciones que se lee como la pizarra de una estacion: horarios grandes, estado por parada, un color por significado. Esta hecho para que el coordinador decida en segundos si el servicio cumple, y para que un evaluador siga cada cifra hasta los registros que la originan. Vive dentro de Odoo 16, asi que hereda su tipografia y su estructura y las ordena con una base clara y fria en lugar de reemplazarlas.

La densidad es media: tarjetas blancas con borde fino sobre un fondo gris azulado muy claro, mucho aire entre bloques (22 px) y poco dentro (10 a 16 px). El color no decora: cada tono del semaforo tiene un unico significado en todo el producto (Odoo, mapa React y editor), y el azul UTA se reserva a la accion y la seleccion.

Rechaza el tablero oscuro generico de "monitoreo GPS" y el formulario de Odoo sin organizar. No hay gradientes decorativos, vidrio ni sombras duras.

**Key Characteristics:**
- Base clara y fria; un solo acento (azul UTA) para accion y seleccion.
- Semaforo fijo con tinta oscura sobre fondo tenue: legible en proyector y bajo el sol.
- Tipografia de sistema con numeros tabulares en todo dato.
- Horarios y retrasos grandes en la tabla operativa, estilo pizarra.
- Una linea de paradas tipo metro como forma propia del producto.
- Mismo vocabulario visual en Odoo (SCSS) y mapa (Tailwind v4 `@theme`).

## Colors

Paleta fria y funcional: neutros azulados, un azul institucional y un semaforo cerrado de cinco significados.

### Primary
- **Azul UTA** (#1b4f9c; `--ut-primary`): accion primaria, seleccion, enlaces, foco, bus en movimiento, pestana activa. Su tenue (#e8f0fb) marca filas seleccionadas y chips "en curso"; pulsado, #164285 (`--ut-primary-press`; `--color-brand-press` en React).

### Secondary (semaforo y estados)
- **Verde a tiempo** (#1e9e5a; fondo #e6f6ee; tinta #0f6b3a): parada visitada, a tiempo, tendencia favorable.
- **Ambar retraso** (#e0a100; fondo #fff5d6; tinta #7a5600): retraso y nada mas, incluido el chip "En curso con retraso" de las filas en curso de la tabla.
- **Rojo omitida** (#d64545; fondo #fdeaea; tinta #9b1f1f): parada omitida, error, tendencia desfavorable; la insignia de cumplimiento del recorrido es roja solo si hubo paradas omitidas.
- **Cian desvio** (#0e7490; fondo #e0f2f7; tinta #0b5566): desviacion de ruta, siempre (incluido el valor de la tarjeta KPI "Desviaciones", `.ut-kpi--dev`, y la insignia de cumplimiento del recorrido que incumple solo por desvio); tambien cuando un widget badge de Odoo la pinte como "info".
- **Gris inactivo** (#8a94a3; fondo #eef1f5): sin dato, pendiente, bus detenido o sin senal. En la barra del dia, programado es #b9c3d0 y cancelado #dbe1e8.
- **Nota:** `--ut-dev` y `--color-dev` valen #0e7490.

### Rutas (paleta categorica)
- **Ocho tonos de ruta** (#2f6fb8, #8b5e34, #6b7a1f, #b45f06, #4b5563, #7c3a3a, #0f766e, #a16207): asignados de forma estable por id de ruta, para distinguir lineas en el mapa y en la leyenda. Ninguno es un tono de semaforo.
- **Ruta seleccionada** siempre en azul UTA (#1b4f9c), mas gruesa; **las no seleccionadas** se atenuan a #a9b2bf.

### Tertiary
- **Rojo insignia UTA** (#b3262e; `--ut-uta`): solo la insignia "UTA" en la barra y la barra lateral. Nunca es estado ni acento.

### Neutral
- **Tinta** (#16202c): titulos y cifras. **Texto** (#2b3644): cuerpo. **Apagado** (#5b6776): etiquetas y metadatos.
- **Borde de banda** (#d3e2f6): filete de la banda principal (`.ut-hero`).
- **Fondo frio** (#f6f8fa): lienzo; tambien hover de filas. **Tarjeta** (#ffffff): toda superficie elevada.
- **Filete** (#e3e8ee) y **filete firme** (#cdd5df): bordes de tarjeta y de controles.

### Named Rules
**The Un-Significado Rule.** Cada tono del semaforo significa una sola cosa en todo el producto. Verde es a tiempo, ambar es retraso, rojo es omitida, cian es desvio, gris es sin dato. Nunca se reutiliza un tono para decorar o para otro estado.

**The Tinta-Sobre-Tenue Rule.** Un estado se escribe con su tinta oscura sobre su fondo tenue (chips, badges, bloques de aviso). El tono saturado queda para puntos, conectores, pines y bordes, no para texto pequeno.

**The Ruta-No-Es-Estado Rule.** Los ocho tonos de ruta son categoricos y estables por id; nunca se usa un tono del semaforo para identificar una ruta, ni un tono de ruta para un estado. Una ruta seleccionada es siempre azul UTA y las demas se atenuan.

**The Azul-Es-Accion Rule.** El azul UTA aparece solo en lo que se puede pulsar o esta seleccionado. Una cifra azul no es un estado.

## Typography

**Display / Body / Label Font:** pila de sistema (`-apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif`), la misma de Odoo; no se carga ninguna fuente web.

**Character:** neutra y de utilidad. La jerarquia sale del peso (600 a 700) y del tamano de las cifras, no de cambiar de familia.

### Hierarchy
- **Display** (700, 30 px / 24 px en movil, 1.1, -0.02em): valor de la tarjeta KPI; el valor secundario (texto, p. ej. "ultima posicion") baja a 22 px.
- **Headline** (700, 24 px, -0.01em): titulo del panel de inicio.
- **Title** (650, 15 px): titulos de bloque y de tarjeta; 16 px para el id de bus en curso.
- **Board time** (600, 26 px, 1.1, -0.02em; 20 px bajo 768 px): hora programada, real y retraso en la tabla operativa. En gris (#8a94a3, 500) cuando no hay dato o no hay retraso.
- **Stat value** (650, 22 px): cifras de resumen en formularios y valor secundario de KPI.
- **Sub-value** (700, 16 px): id del bus en curso y sub-valores de tarjeta.
- **Body** (400 a 500, 14 px): contenido de listas y navegacion lateral.
- **Control** (600, 13 px): botones, enlaces, titulos de seccion de formulario y nombre de incidencia.
- **Label** (600, 12 px): etiquetas, chips, leyendas.
- **Meta** (600, 11 px): metadato de parada en la linea metro y encabezados de la tabla operativa (mayusculas, 0.04em, color apagado).
- **Insignia** (800, 10 px, 0.6 px): solo la insignia "UTA" de la barra superior.

### Named Rules
**The Tabulares Rule.** Todo numero (horas, retrasos, porcentajes, contadores) usa `font-variant-numeric: tabular-nums` para que las columnas no bailen.

**The Pizarra Rule.** En la tabla operativa el horario es el protagonista: 26 px, peso 600, mas grande que cualquier otro dato de la fila.

## Layout

Panel de inicio en dos columnas: barra lateral clara fija de 248 px y contenido fluido con relleno de 20 a 24 px y 22 px entre bloques. Orden vertical del contenido: banda principal con el estado del dia (`.ut-hero`), KPI de servicio (5 columnas), KPI de GPS (4 columnas), mapa con buses en curso (1.6fr / 1fr), tabla del dia con incidencias (tabla a ancho completo, con incidencias debajo en dos columnas; desde 1760 px se divide 2.2fr / 1fr con incidencias a la derecha). Pensado para cientos de rutas, buses y recorridos: la tabla pagina en servidor (40 filas, con busqueda y filtros), los buses en curso muestran los 6 mas retrasados con un enlace "Ver los N en curso", y el selector de ruta muestra como maximo 60 resultados. Ritmo base de 4 px; separaciones usadas: 8, 10, 12, 16, 22, 24.

Responsive, tal como esta construido:
- Hasta 1279 px: KPI de 5 pasan a 3 columnas y de 4 a 2; las divisiones en dos columnas se apilan.
- Hasta 991 px: la barra lateral se vuelve una banda superior (sin marca ni accesos rapidos; conserva periodo y aviso), el contenido pasa a bloque con relleno de 16 px.
- Hasta 575 px: KPI en 2 columnas con valor de 24 px, mapa de 320 px minimo.
- Hasta 767 px (formularios): las tarjetas de resumen pasan a 2 columnas y la tabla reduce relleno y horas a 20 px.
- Mapa React: a menos de 640 px se oculta el control de zoom.

Linea de paradas: `.ut-line__scroll` desplaza horizontalmente con un minimo de 88 px por parada. Mapa: con mas de 8 rutas las no seleccionadas se dibujan finas (3 px, opacidad 0.65); con mas de 40 vehiculos los buses se agrupan en cumulos. En el mapa React el selector de vehiculos pasa a un campo con busqueda (datalist) desde 13 dispositivos y los marcadores usan el mismo cumulo.

Mapa incrustado: marco con altura `clamp(360px, 56vh, 560px)`; variante alta `clamp(480px, 74vh, 760px)`.

## Elevation & Depth

Casi plano: la profundidad la da el borde fino de 1 px (#e3e8ee) mas una sombra ambiental muy suave; el estado (hover, seleccion) se dice con color de borde, no con mas sombra. Los pines del mapa llevan un anillo blanco de 3 px para separarlos del trazado.

### Shadow Vocabulary
- **Tarjeta** (`box-shadow: 0 1px 2px rgba(22,32,44,.06), 0 2px 8px rgba(22,32,44,.04)`): tarjetas, KPI, marco de mapa, hoja del formulario.
- **Panel flotante** (`0 1px 2px rgba(22,32,44,.06), 0 4px 14px rgba(22,32,44,.08)`): paneles sobre el mapa React.
- **Hover de KPI** (`0 6px 16px rgba(27,79,156,.14)` con borde azul y elevacion de 2 px, solo con cursor fino): solo en tarjetas que se pueden pulsar.
- **Pin de mapa** (`0 0 0 3px #fff, 0 2px 6px rgba(22,32,44,.35)`): bus y parada; seleccionado anade un halo azul de 6 px al 35 %.
- **Segmento activo** (`0 1px 2px rgba(22,32,44,.12)`).

### Named Rules
**The Borde-Antes-Que-Sombra Rule.** Toda superficie lleva primero un filete de 1 px; la sombra solo la separa del fondo y nunca supera 14 px de difuminado.

## Shapes

Esquinas suaves y consistentes: tarjetas, KPI, tarjetas de resumen y marco de mapa a 10 px; paneles flotantes a 12 px; botones, selects y controles a 8 px; segmentos y enlaces de navegacion a 6 a 8 px; chips y etiquetas de bus en pildora (999 px); la insignia UTA de la barra a 4 px (la de la barra lateral, 6 px); las muestras de ruta de la leyenda y los remates de linea, 2 px. Los marcadores son circulos (bus 30 a 34 px, parada 26 px, fin de ruta 22 px, reproduccion 40 px). El conector de la linea de paradas es una barra de 4 px; el tramo pendiente es discontinuo.

## Components

### Tarjeta KPI
Etiqueta apagada de 13 px, valor de 30 px en tinta, y tendencia de 12 px debajo (verde favorable, rojo desfavorable, apagado sin periodo previo). Es un boton cuando el indicador baja a los registros que lo originan; entonces su borde pasa a azul al pasar el cursor. Sin dato muestra una raya en gris, nunca un cero inventado. Padding 14 x 16 px.

### Chip de semaforo
Pildora de 22 px de alto, 12 px / 600, tinta oscura sobre fondo tenue. Variantes: ok, warn, bad, dev, live (azul tenue), idle. Los badges nativos de Odoo (`text-bg-success`, `warning`, `danger`, `info`) se remapean a la misma paleta.

### Tabla de salidas (`.ut-board`)
Tabla con encabezado fijo, filas de 10 x 12 px separadas por filete, hover en fondo frio y fila completa pulsable. Columnas: Ruta, Bus, Programada, Real, Retraso, Estado, Desvio. Horas y retraso a 26 px; retraso en ambar solo si existe; las filas en curso con retraso llevan el chip ambar "En curso con retraso"; columnas numericas alineadas a la derecha.

### Linea de paradas tipo metro (`.ut-line` / `.ut-st`)
Una linea con una estacion por parada. Punto de 18 px con borde de 3 px: visitada (verde), con retraso (ambar), omitida (rojo, nombre tachado), pendiente (blanco, conector discontinuo), siguiente (borde azul). Bajo cada punto, nombre (12 px, maximo 2 lineas) y metadato tabular (11 px). El bus es un circulo azul de 26 px con anillo blanco sobre la linea.

### Ficha de formulas (`.ut-ficha`)
Tabla simple de formulas de metricas: encabezado de 12 px apagado, celdas de 10 x 12 px con filete, cifras tabulares, desplazamiento horizontal en pantallas estrechas. Sin badges de Bootstrap.

### Marco de mapa
Mapa claro de calles de Ambato con los azulejos desaturados (`saturate(.3) brightness(1.06) contrast(.92)`) para que destaquen rutas y buses. Marco con borde, esquinas de 10 px y una barra superior de 13 px con enlace azul. Marcadores: bus (azul en movimiento, gris apagado detenido, gris inactivo sin dato), parada con borde de estado, fin de ruta en tinta, reproduccion en azul con insignia de velocidad.

### Tarjetas de resumen (`.ut-stat`)
Cuadricula auto-ajustable (minimo 150 px, o 4 fijas) con etiqueta de 12 px y cifra de 22 px; la cifra toma tinta de estado (ok, warn, bad) solo cuando el dato es un estado. Reemplazan cualquier tarjeta con degradado.

### Banda del dia (`.ut-hero` / `.ut-day`)
Banda plana en azul tenue (#e8f0fb) con filete #d3e2f6 y 14 px de radio, sin sombra ni degradado. Contiene el porcentaje del dia (40 px / 700, tabular; 32 px bajo 576 px; si no hay recorridos, una etiqueta de 18 px en gris) y una barra segmentada de 16 px con un segmento por estado: a tiempo (verde), retraso (ambar), omitida (rojo), en curso (azul), programado (#b9c3d0), cancelado (#dbe1e8). Cada segmento es un boton que filtra la tabla; la leyenda debajo repite los conteos.

### Selector de ruta (`.ut-combo`)
Disparador de 40 px con nombre de la ruta y contador, y un popover con busqueda y maximo 60 resultados; si hay mas, un aviso invita a escribir. El popover aparece en 150 ms con `scale(0.97)` a opacidad completa desde su origen (arriba a la izquierda).

### Herramientas de la tabla
Busqueda `.ut-search` de 32 px, chips de filtro `.ut-fchip` (pildora de 28 px, 12 px / 600, activo con relleno azul UTA y texto blanco) y pie con "Mostrando N de M" y "Mostrar 40 mas" (paginacion en servidor, con busqueda y filtros). Un bus con retraso en curso usa `.ut-bus--late` (ambar con tinta oscura); los cumulos `.ut-cluster` son circulos azules de 38 px, 13 px / 700, con anillo blanco.

### Control segmentado
Cada segmento reacciona a la pulsacion con `scale(0.97)`. Pista gris tenue de 3 px de relleno con tres botones; el activo es blanco con texto azul y sombra minima. Selecciona el periodo (7, 30 y 90 dias).

### Botones y controles
- **Primario:** relleno azul UTA, texto blanco, 34 px de alto, 8 px de radio; pulsado #164285.
- **Secundario:** blanco con borde firme; al pasar el cursor, borde y texto azules. Los botones de cabecera de formulario que no son primarios usan este estilo.
- **Icono:** 30 px cuadrado, mismo tratamiento. **Select / boton del mapa:** 32 px; estado "presionado" en azul tenue con borde azul.
- **Foco:** contorno de 2 px azul con 2 px de separacion en todo el producto.

### Paneles y listas
Panel blanco con filete y 12 px de radio; cabecera de tarjeta con filete inferior; filas de lista con filete entre ellas y hover en fondo frio, la seleccionada en azul tenue; avisos en un bloque ambar tenue; estados vacios con icono gris y texto breve.

### Movimiento
Curva unica: `cubic-bezier(0.23, 1, 0.32, 1)` (`--ut-ease` en Odoo, `--ease-out` en React). Lo que se pulsa responde en menos de 160 ms: color, borde y fondo a 150 ms; la pulsacion encoge a `scale(0.97)` en botones, chips y segmentos (`0.985` en tarjetas KPI, `0.94` en botones de icono). El levantamiento de la tarjeta KPI (`translateY(-2px)` con sombra azul tenue) ocurre solo dentro de `@media (hover: hover) and (pointer: fine)`. Cada contenedor tiene una sola entrada: `.ut-rise` de 260 ms (8 px y opacidad) con 45 ms de escalonado entre elementos, una vez. El popover del selector entra en 150 ms desde su origen. El esqueleto de carga pulsa en opacidad (1 a 0.55, 1.4 s). En el mapa React, `.ut-fade-in` dura 180 ms. Nada se anima en acciones frecuentes: filtrar la tabla, buscar y actualizar son instantaneos. Con `prefers-reduced-motion: reduce` se elimina todo lo anterior (entradas, popover, pulso, transformaciones de pulsacion).

## Do's and Don'ts

### Do:
- **Do** usar el semaforo con un solo significado: verde a tiempo, ambar retraso, rojo parada omitida, cian desvio, gris sin dato.
- **Do** escribir los estados con tinta oscura sobre fondo tenue (`*-ink` sobre `*-weak`).
- **Do** reservar el azul UTA (#1b4f9c) a acciones, seleccion y foco.
- **Do** usar numeros tabulares en cada cifra, y horarios de 26 px en la tabla operativa.
- **Do** dar a cada tarjeta un filete de 1 px y 10 px de radio; sombra solo la ambiental del vocabulario.
- **Do** mostrar un indicador sin dato como raya gris, y hacer que cada KPI baje a sus registros.
- **Do** mantener los mismos valores en `ut_theme.scss` y en `@theme` de `index.css`: si cambia uno, cambia el otro.
- **Do** usar la curva `cubic-bezier(0.23, 1, 0.32, 1)`, transiciones de 150 a 260 ms, `scale(0.97)` al pulsar, y respetar `prefers-reduced-motion`.
- **Do** pensar cada lista para cientos de elementos: paginar en servidor, buscar, filtrar y mostrar solo los mas relevantes con un enlace al resto.
- **Do** dibujar la ruta seleccionada en azul UTA y atenuar las demas a #a9b2bf; agrupar buses en cumulos por encima de 40 vehiculos.
- **Do** mantener `--ut-dev` / `--color-dev` en cian (#0e7490).
- **Do** marcar los datos simulados como tales; nunca se presentan como reales.

### Don't:
- **Don't** usar ambar para nada que no sea retraso, ni rojo para el desvio: la desviacion es siempre cian.
- **Don't** usar el rojo de la insignia UTA (#b3262e) como estado o acento.
- **Don't** mostrar coordenadas fuera del detalle del vehiculo.
- **Don't** introducir Inter u otra fuente web, ni cambiar la pila de sistema.
- **Don't** usar gradientes decorativos, vidrio esmerilado, modo oscuro tipo "centro de monitoreo" ni sombras duras con desplazamiento.
- **Don't** colorear texto pequeno con el tono saturado del semaforo; usar su tinta.
- **Don't** animar acciones frecuentes (filtrar, buscar, actualizar), ni levantar tarjetas en pantallas tactiles.
- **Don't** usar violeta ni purpura en el producto: la desviacion es cian.
- **Don't** usar un tono de semaforo para identificar una ruta.
- **Don't** pintar una cifra de azul para sugerir un estado.
- **Don't** reemplazar las tarjetas de resumen por tarjetas con degradado.
