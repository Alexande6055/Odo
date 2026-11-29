# -*- coding: utf-8 -*-
"""
Poblado de datos de demostración (SIMULADOS) para fleet_traccar en Ambato, Ecuador.

Ejecutar dentro del contenedor de Odoo con el shell de Odoo (ver README.md):

    odoo shell -d <base> --db_host=db --db_user=odoo --db_password=odoo --no-http

Qué hace
--------
* Reemplaza el trazado de las 3 rutas por geometría real de calles de Ambato
  (OSRM, ver ambato_routes.json) densificada a <= 20 m entre vértices.
* Crea conductores, 5 buses (con IMEI de GPS), mantenimientos, SOAT y odómetro.
* Simula ~3 semanas de recorridos con puntos GPS y deja que el MOTOR DEL MÓDULO
  (transport.trip.action_analyze_trip) detecte retrasos, paradas omitidas,
  desvíos y pérdidas de señal. Las incidencias no se escriben a mano, salvo las
  de tipo "otra" e "incompleto", que el motor no genera.
* Crea resúmenes de métricas (global, por ruta, por semana y por vehículo).

Todo registro creado lleva la marca "[DATO SIMULADO]" (el enunciado del proyecto
exige identificar los datos simulados). El script es re-ejecutable: antes de
crear borra únicamente lo que lleva esa marca.
"""
import json
import math
import random
import time
from datetime import datetime, timedelta

from odoo.addons.fleet_traccar.models.geo_utils import (
    calculate_total_path_distance, haversine_distance)

SIM = '[DATO SIMULADO]'
UTC_OFFSET = timedelta(hours=5)            # Ecuador = UTC-5, sin horario de verano
rng = random.Random(20261128)
DATA = json.load(open('/tmp/ambato_routes.json'))
T0 = time.time()


def log(*a):
    print('[seed %5.1fs]' % (time.time() - T0), *a, flush=True)


# ============================================================ geometría
M_LAT = 110574.0


def m_lon(lat):
    return 111320.0 * math.cos(math.radians(lat))


def densify(line, max_step=20.0):
    out = [line[0]]
    for a, b in zip(line, line[1:]):
        d = haversine_distance(a[0], a[1], b[0], b[1])
        n = max(1, int(math.ceil(d / max_step)))
        for i in range(1, n + 1):
            out.append((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n))
    return out


class Geo:
    def __init__(self, line):
        self.line = line
        self.cum = [0.0]
        for a, b in zip(line, line[1:]):
            self.cum.append(self.cum[-1] + haversine_distance(a[0], a[1], b[0], b[1]))
        self.length = self.cum[-1]

    def at(self, s):
        s = min(max(s, 0.0), self.length)
        lo, hi = 0, len(self.cum) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self.cum[mid] <= s:
                lo = mid
            else:
                hi = mid
        seg = (self.cum[hi] - self.cum[lo]) or 1e-9
        f = (s - self.cum[lo]) / seg
        a, b = self.line[lo], self.line[hi]
        lat = a[0] + (b[0] - a[0]) * f
        lon = a[1] + (b[1] - a[1]) * f
        dx = (b[1] - a[1]) * m_lon(a[0])
        dy = (b[0] - a[0]) * M_LAT
        n = math.hypot(dx, dy) or 1.0
        return lat, lon, (dx / n, dy / n)


def shift(lat, lon, tvec, dist):
    """Desplaza el punto `dist` metros a la izquierda (dist<0: derecha) del rumbo."""
    nx, ny = -tvec[1], tvec[0]
    return lat + ny * dist / M_LAT, lon + nx * dist / m_lon(lat)


def foot_arcs(geo, legs, stops_ll):
    """Punto de la polilínea más cercano a cada parada (pie de la perpendicular).
    Devuelve [(arco_m, distancia_a_la_parada_m)] en orden de recorrido."""
    cumleg = [0.0]
    for l in legs:
        cumleg.append(cumleg[-1] + l[0] * 1000.0)
    total = cumleg[-1] or 1.0
    out, prev = [], -1e9
    for k, (slat, slon) in enumerate(stops_ll):
        exp = cumleg[k] / total * geo.length
        best = None
        mlon = m_lon(slat)
        for i in range(len(geo.line) - 1):
            if abs(geo.cum[i] - exp) > 650 or geo.cum[i] <= prev + 100:
                continue
            a, b = geo.line[i], geo.line[i + 1]
            ax, ay = (a[1] - slon) * mlon, (a[0] - slat) * M_LAT
            bx, by = (b[1] - slon) * mlon, (b[0] - slat) * M_LAT
            vx, vy = bx - ax, by - ay
            vv = vx * vx + vy * vy or 1e-9
            t = min(1.0, max(0.0, -(ax * vx + ay * vy) / vv))
            d = math.hypot(ax + t * vx, ay + t * vy)
            if best is None or d < best[0]:
                best = (d, geo.cum[i] + t * (geo.cum[i + 1] - geo.cum[i]))
        out.append((best[1], best[0]))
        prev = best[1]
    return out


def smooth(u):
    return u - math.sin(2 * math.pi * u) / (2 * math.pi)


# ============================================================ simulación de un recorrido
def _simulate_once(rt, dirn, sched_start, scen, cutoff=None, attempt=0):
    d = rt[dirn]
    geo, arcs, offs, stops, D = d['geo'], [a[0] for a in d['arcs']], d['offs'], d['stops'], d['D']
    n = len(stops)
    seg_len = [arcs[k + 1] - arcs[k] for k in range(n - 1)]
    early = [-rng.uniform(0.4, 1.8) for _ in range(n)]
    delay = early[:]
    missed, dev, gps, kl, brk = set(), None, None, None, None

    if scen in ('delayed', 'multi'):
        r = rng.random()
        dend = rng.uniform(1.5, 8) if r < 0.6 else (rng.uniform(8, 15) if r < 0.9 else rng.uniform(15, 25))
        d0 = rng.uniform(0.2, min(3.0, dend * 0.6))
        for k in range(n):
            delay[k] = d0 + (dend - d0) * offs[k] / D + (rng.uniform(-0.3, 0.3) if 0 < k < n - 1 else 0)
        delay[0], delay[-1] = d0, dend
    if scen in ('missed', 'multi'):
        missed = {rng.randint(1, n - 2)}
    if scen == 'deviation':
        g = rng.randint(0, n - 2)
        dev = dict(g=g, amp=rng.uniform(250, 430) + 25 * attempt, side=rng.choice((-1, 1)))
        x = rng.uniform(1.0, 5.0)
        for k in range(g + 1, n):
            delay[k] = early[k] + x
    if scen == 'gps_lost':
        gps = max(range(n - 1), key=lambda k: (offs[k + 1] - offs[k]) + rng.random() * 0.01)
        extra = max(2.0, 11.4 - ((offs[gps + 1] - offs[gps]) - 0.5)) + rng.uniform(0, 1.5)
        for k in range(gps + 1, n):
            delay[k] = early[k] + extra
    if scen == 'incomplete':
        kl = rng.choice([0, 1, 1, 2])
        brk = rng.uniform(0.35, 0.7)

    A = [sched_start + timedelta(minutes=offs[k] + delay[k]) for k in range(n)]
    A = [a.replace(microsecond=0) for a in A]
    dwell = [40] + [30] * (n - 1)
    visits = [k for k in range(n) if k not in missed and (kl is None or k <= kl)]

    # lado hacia el que se desplaza la ruta alterna al omitir una parada (lejos de la parada)
    miss_side = {}
    for m in missed:
        lat, lon, tv = geo.at(arcs[m])
        sx, sy = (stops[m].longitude - lon) * m_lon(lat), (stops[m].latitude - lat) * M_LAT
        miss_side[m] = (-1 if (sx * -tv[1] + sy * tv[0]) > 0 else 1) * (-1 if attempt % 2 else 1)
    miss_amp = rng.uniform(95, 125) if attempt < 2 else rng.uniform(100, 138)

    def lateral(s):
        L = 0.0
        for m in missed:
            a = abs(s - arcs[m])
            if a < 250:
                L += miss_amp * (1 - a / 250.0) * miss_side[m]
        if dev:
            g = dev['g']
            c = (arcs[g] + arcs[g + 1]) / 2
            w = min(450.0, 0.35 * seg_len[g])
            if abs(s - c) < w:
                L += dev['amp'] * dev['side'] * math.cos(math.pi * (s - c) / (2 * w)) ** 2
        return L

    disp = []                                                 # puntos desplazados (para validar la detección)

    def moving_point(s):
        lat, lon, tv = geo.at(s)
        L = lateral(s)
        if L:
            lat, lon = shift(lat, lon, tv, L)
            disp.append((lat, lon))
        elif min(abs(s - arcs[k]) for k in visits) > 80:     # ruido GPS lejos de las paradas
            lat += rng.gauss(0, 2.5) / M_LAT
            lon += rng.gauss(0, 2.5) / m_lon(lat)
        return lat, lon

    pts = []
    for k in visits:                                          # permanencia en parada
        lat, lon, _tv = geo.at(arcs[k])
        pts.append((A[k], lat, lon, 'dwell'))
        pts.append((A[k] + timedelta(seconds=dwell[k]), lat, lon, 'dwell'))
    for i, j in zip(visits, visits[1:]):                      # tramos en movimiento
        if gps is not None and i == gps and j == gps + 1:
            continue                                          # sin señal en este tramo
        t0 = A[i] + timedelta(seconds=dwell[i])
        total = (A[j] - t0).total_seconds()
        m = 1
        while True:
            tt = m * 30.0 + rng.uniform(-4, 4)
            if tt >= total - 12:
                break
            lat, lon = moving_point(arcs[i] + smooth(tt / total) * (arcs[j] - arcs[i]))
            pts.append((t0 + timedelta(seconds=tt), lat, lon, 'move'))
            m += 1
        if dev and dev['g'] == i and j == i + 1:             # punto exacto en el pico del desvío
            c = (arcs[i] + arcs[j]) / 2
            lo_u, hi_u = 0.0, 1.0
            for _ in range(30):
                mid_u = (lo_u + hi_u) / 2
                if arcs[i] + smooth(mid_u) * (arcs[j] - arcs[i]) < c:
                    lo_u = mid_u
                else:
                    hi_u = mid_u
            lat, lon = moving_point(c)
            pts.append((t0 + timedelta(seconds=lo_u * total), lat, lon, 'move'))
    if kl is not None:                                        # falla mecánica en el siguiente tramo
        t0 = A[kl] + timedelta(seconds=dwell[kl])
        total = (offs[kl + 1] - offs[kl]) * 60.0 - dwell[kl]
        seg = arcs[kl + 1] - arcs[kl]
        m = 1
        while m * 30.0 / total <= brk:
            lat, lon = moving_point(arcs[kl] + smooth(m * 30.0 / total) * seg)
            pts.append((t0 + timedelta(seconds=m * 30.0), lat, lon, 'move'))
            m += 1
        lat, lon = moving_point(arcs[kl] + smooth(brk) * seg)
        t_stuck = t0 + timedelta(seconds=m * 30.0)
        for q in range(int(rng.uniform(3, 5))):
            pts.append((t_stuck + timedelta(seconds=60 * q), lat, lon, 'stuck'))

    all_ll = [(p[1], p[2]) for p in pts]
    pts.sort(key=lambda p: p[0])
    clean, last_t = [], None
    for p in pts:                                             # un registro por segundo (unique trip+timestamp)
        t = p[0].replace(microsecond=0)
        if last_t is not None and t <= last_t:
            t = last_t + timedelta(seconds=1)
        clean.append((t,) + p[1:])
        last_t = t
    pts = [p for p in clean if cutoff is None or p[0] <= cutoff]

    out, prev = [], None
    for t, lat, lon, kind in pts:
        if prev is None or kind in ('dwell', 'stuck'):
            sp = 0.0
        else:
            dt = max(1.0, (t - prev[0]).total_seconds())
            sp = haversine_distance(prev[1], prev[2], lat, lon) / dt * 3.6 + rng.gauss(0, 1.2)
            sp = round(min(65.0, max(0.0, sp)), 1)
        valid = not (kind == 'move' and rng.random() < 0.004)
        out.append((t, lat, lon, sp, valid))
        prev = (t, lat, lon)
    start = A[0] + timedelta(seconds=dwell[0])
    end = out[-1][0] if kl is not None else A[-1]
    return dict(pts=out, A=A, delay=delay, visits=visits, missed=missed, start=start, end=end,
                incomplete=kl is not None, disp=disp, all_ll=all_ll)


def simulate(rt, dirn, sched_start, scen, cutoff=None):
    """Genera el recorrido y lo valida con la geometría del motor de detección:
    - parada omitida  -> ningún punto a menos de (radio + 10 m) y sin desvío espurio;
    - desvío          -> algún punto a más de (tolerancia + 20 m) del trazado."""
    d = rt[dirn]
    allowed = rt['route'].allowed_deviation_meters or 150.0
    sim = None
    for attempt in range(12):
        sim = _simulate_once(rt, dirn, sched_start, scen, cutoff, attempt)
        ok = True
        devs = [min(haversine_distance(la, lo, a, b) for a, b in d['geo'].line) for la, lo in sim['disp']]
        for m in sim['missed']:
            st = d['stops'][m]
            if min(haversine_distance(la, lo, st.latitude, st.longitude) for la, lo in sim['all_ll']) <= (st.proximity_radius or 50) + 10:
                ok = False
        if sim['missed'] and devs and max(devs) > allowed - 12:
            ok = False
        if scen == 'deviation' and (not devs or max(devs) < allowed + 20):
            ok = False
        if ok:
            return sim
    log('  AVISO: no se pudo validar el escenario %s tras 12 intentos' % scen)
    return sim


# ============================================================ catálogos
CAUSES_DELAY = [
    'Congestión vehicular en hora pico', 'Lluvia intensa que redujo la velocidad de circulación',
    'Obras viales con paso restringido a un carril', 'Mayor tiempo de ascenso y descenso de estudiantes',
    'Tráfico denso en el centro de Ambato', 'Semáforos fuera de servicio en una intersección',
]
NOTES = {
    'compliant': ['Recorrido conforme: todos los puntos de control dentro del horario previsto.'],
    'delayed': ['Recorrido con retraso. Causa: %s.'],
    'missed': ['Parada omitida: el bus tomó una calle paralela por cierre temporal de la vía.'],
    'deviation': ['Desvío del trazado oficial por trabajos de asfaltado / cierre de calle.'],
    'gps_lost': ['Interrupción de señal GPS durante el trayecto (zona sin cobertura de datos móviles).'],
    'incomplete': ['Recorrido incompleto: el bus se detuvo por falla mecánica y fue retirado a taller.'],
    'multi': ['Recorrido con múltiples incumplimientos: retraso y parada omitida. Causa: %s.'],
}
OTHER_INCIDENTS = [
    ('Pasajero con malestar: parada prolongada', 'low', 'Un estudiante se descompensó a bordo; el conductor detuvo el bus unos minutos y prestó ayuda.'),
    ('Frenado de emergencia por vehículo particular', 'low', 'Un vehículo particular invadió el carril; sin heridos ni daños.'),
    ('Puerta trasera con falla', 'medium', 'La puerta trasera no cerraba correctamente; se revisó en cabecera antes de continuar.'),
    ('Bloqueo vial por manifestación', 'medium', 'Manifestación frente al campus obligó a reducir la velocidad durante varios minutos.'),
    ('Objeto olvidado en el bus', 'low', 'Se reportó una mochila olvidada; se entregó en la oficina de transporte.'),
    ('Ruido anormal en el motor', 'medium', 'El conductor reportó ruido en el motor; se programó revisión preventiva.'),
    ('Conductor de relevo no disponible', 'low', 'Salida con pocos minutos de demora por cambio de turno del conductor.'),
]
TIMETABLE = [   # (placa, ruta, sentido, hora local de salida)
    ('TBA-1001', 'UTA-R01', 'out', '06:30'), ('TBA-1001', 'UTA-R01', 'in', '07:10'),
    ('TBA-1001', 'UTA-R01', 'out', '12:30'), ('TBA-1001', 'UTA-R01', 'in', '13:10'),
    ('TBA-2002', 'UTA-R01', 'out', '07:30'), ('TBA-2002', 'UTA-R01', 'in', '08:10'),
    ('TBA-2002', 'UTA-R01', 'out', '17:00'), ('TBA-2002', 'UTA-R01', 'in', '17:40'),
    ('TBA-3003', 'UTA-R02', 'out', '06:45'), ('TBA-3003', 'UTA-R02', 'in', '07:35'),
    ('TBA-3003', 'UTA-R02', 'out', '12:50'), ('TBA-3003', 'UTA-R02', 'in', '13:40'),
    ('TBA-4004', 'UTA-R02', 'out', '08:00'), ('TBA-4004', 'UTA-R02', 'in', '08:50'),
    ('TBA-4004', 'UTA-R02', 'out', '16:30'), ('TBA-4004', 'UTA-R02', 'in', '17:20'),
    ('TBA-5005', 'UTA-R03', 'out', '06:50'), ('TBA-5005', 'UTA-R03', 'in', '07:25'),
    ('TBA-5005', 'UTA-R03', 'out', '14:00'), ('TBA-5005', 'UTA-R03', 'in', '14:35'),
]
SATURDAY = [t for t in TIMETABLE if t[0] in ('TBA-1001', 'TBA-3003', 'TBA-5005') and t[3] < '08:00']
CANCELLED = {('2026-11-12', 'TBA-4004', '16:30'): 'Cancelado: bus en mantenimiento correctivo (cambio de embrague).',
             ('2026-11-18', 'TBA-3003', '13:40'): 'Cancelado: conductor con licencia médica sin reemplazo disponible.',
             ('2026-11-25', 'TBA-5005', '14:00'): 'Cancelado: vía cerrada por evento deportivo en el polideportivo.'}


def pick_scenario(day_idx, n_days, hour, code):
    trend = 1.35 - 0.55 * day_idx / max(1, n_days - 1)          # mejora gradual a lo largo del periodo
    peak = 1.6 if hour in (6, 7, 17) else 1.0
    r2 = 1.25 if code == 'UTA-R02' else 1.0
    f = trend * peak * r2
    probs = [('delayed', 0.15 * f), ('missed', 0.04 * trend), ('deviation', 0.035 * trend),
             ('gps_lost', 0.025), ('incomplete', 0.012), ('multi', 0.02 * f)]
    r, acc = rng.random(), 0.0
    for name, p in probs:
        acc += p
        if r < acc:
            return name
    return 'compliant'


# ============================================================ 0. limpieza (solo lo marcado)
Trip = env['transport.trip']
Incident = env['transport.trip.incident']
Route = env['transport.route']
Vehicle = env['fleet.vehicle']
Partner = env['res.partner']

log('Limpiando datos simulados previos...')
Trip.search([('notes', 'like', SIM)]).unlink()
env['transport.metrics.summary'].search([('name', 'like', 'datos simulados')]).unlink()
sim_tag = env['fleet.vehicle.tag'].search([('name', '=', 'Datos simulados')])
if sim_tag:
    old_veh = Vehicle.with_context(active_test=False).search([('tag_ids', 'in', sim_tag.ids)])
    env['fleet.vehicle.assignation.log'].search([('vehicle_id', 'in', old_veh.ids)]).unlink()
    for model in ('fleet.vehicle.log.services', 'fleet.vehicle.log.contract', 'fleet.vehicle.odometer'):
        env[model].with_context(active_test=False).search([('vehicle_id', 'in', old_veh.ids)]).unlink()
    old_veh.unlink()
try:
    with env.cr.savepoint():
        Partner.search([('comment', 'like', SIM)]).unlink()
except Exception as e:
    log('  (no se pudieron borrar algunos contactos simulados previos:', str(e)[:80], ')')

# ============================================================ 1. compañía y parámetros
company = env.company
if company.name == 'My Company':
    company.write({'name': 'Universidad Técnica de Ambato (UTA)', 'city': 'Ambato',
                   'state_id': env['res.country.state'].search([('country_id.code', '=', 'EC'), ('name', 'ilike', 'Tungurahua')], limit=1).id,
                   'street': 'Av. Los Chasquis y Río Payamino'})
ICP = env['ir.config_parameter'].sudo()
for key, val in (('fleet_traccar.server_url', 'http://traccar:8082'), ('fleet_traccar.map_url', 'http://localhost:3050')):
    if not ICP.get_param(key):
        ICP.set_param(key, val)

# ============================================================ 2. rutas con trazado real
log('Actualizando trazados de rutas con calles reales de Ambato...')
RT = {}
for code in ('UTA-R01', 'UTA-R02', 'UTA-R03'):
    route = Route.search([('code', '=', code)], limit=1)
    stops = route.stop_ids.sorted('sequence')
    raw = DATA[code]
    D_out, D_in = route.estimated_duration, route.return_duration
    rt = {'route': route}
    for dirn, key in (('out', 'out'), ('in', 'ret')):
        r = raw[key]
        geo = Geo(densify([tuple(p) for p in r['line']]))
        order = list(stops) if dirn == 'out' else list(reversed(list(stops)))
        arcs = foot_arcs(geo, r['legs'], [(s.latitude, s.longitude) for s in order])
        for s, (arc, dist) in zip(order, arcs):
            if dist > (s.proximity_radius or 50) - 5:
                log('  AVISO: %s %s a %.0f m del trazado (radio %.0f m)' % (code, s.name[:30], dist, s.proximity_radius))
        offs = [float(s.expected_offset_minutes) for s in order] if dirn == 'out' else \
               [(D_out - s.expected_offset_minutes) * (D_in / D_out) for s in order]
        rt[dirn] = dict(geo=geo, arcs=arcs, stops=order, offs=offs, D=D_out if dirn == 'out' else D_in)
    RT[code] = rt
    route.write({
        'reference_coordinates': json.dumps([[round(a, 6), round(b, 6)] for a, b in rt['out']['geo'].line]),
        'return_coordinates': json.dumps([[round(a, 6), round(b, 6)] for a, b in rt['in']['geo'].line]),
        'outbound_distance': round(raw['out']['dist_km'], 2),
        'return_distance': round(raw['ret']['dist_km'], 2),
    })
    stops.write({'stop_direction': 'both'})
    log('  %s: ida %.2f km (%d vértices) / retorno %.2f km (%d vértices)' % (
        code, raw['out']['dist_km'], len(rt['out']['geo'].line), raw['ret']['dist_km'], len(rt['in']['geo'].line)))
env.cr.commit()

# ============================================================ 3. conductores, buses y logística de flota
log('Creando conductores y vehículos...')
state_reg = env['fleet.vehicle.state'].search([('name', '=', 'Matriculado')], limit=1)
tag_bus = env['fleet.vehicle.tag'].create({'name': 'Bus universitario', 'color': 4}) if not env['fleet.vehicle.tag'].search([('name', '=', 'Bus universitario')]) else env['fleet.vehicle.tag'].search([('name', '=', 'Bus universitario')], limit=1)
tag_sim = env['fleet.vehicle.tag'].search([('name', '=', 'Datos simulados')], limit=1) or env['fleet.vehicle.tag'].create({'name': 'Datos simulados', 'color': 1})
state_tung = env['res.country.state'].search([('country_id.code', '=', 'EC'), ('name', 'ilike', 'Tungurahua')], limit=1)
ec = env['res.country'].search([('code', '=', 'EC')], limit=1)


def brand(name):
    return env['fleet.vehicle.model.brand'].search([('name', '=', name)], limit=1) or env['fleet.vehicle.model.brand'].create({'name': name})


def vmodel(bname, mname):
    b = brand(bname)
    return env['fleet.vehicle.model'].search([('name', '=', mname), ('brand_id', '=', b.id)], limit=1) or \
        env['fleet.vehicle.model'].create({'name': mname, 'brand_id': b.id})


DRIVERS = [
    ('Luis Fernando Caiza Toapanta', '0998123401', 'Calle Bolívar y Mera, Ambato'),
    ('Segundo Ángel Chiluisa Masaquiza', '0998123402', 'Av. Cevallos y Montalvo, Ambato'),
    ('Carmen Rosa Yanchapaxi Sailema', '0998123403', 'Av. Los Guaytambos, Ambato'),
    ('Wilson Patricio Quishpe Sigcha', '0998123404', 'Atocha - Ficoa, Ambato'),
    ('Jorge Eduardo Naranjo Villacís', '0998123405', 'Huachi Chico, Ambato'),
]
drivers = []
for name, mobile, street in DRIVERS:
    drivers.append(Partner.create({
        'name': name, 'mobile': mobile, 'street': street, 'city': 'Ambato', 'state_id': state_tung.id,
        'country_id': ec.id, 'function': 'Conductor de bus universitario', 'tz': 'America/Guayaquil',
        'lang': 'es_EC', 'comment': SIM + ' Conductor ficticio para demostración del sistema.'}))

VEH = [
    ('TBA-1001', '8632940401001', ('Hino', 'AK8 Bus Urbano'), 'Blanco con franjas azules', 42, 2021, 142000, 61250),
    ('TBA-2002', '8632940402002', ('Mercedes', 'OF-1721 Bus Urbano'), 'Blanco con franjas azules', 44, 2020, 158000, 88340),
    ('TBA-3003', '8632940403003', ('Volkswagen', 'Volksbus 17.230 OD'), 'Blanco con franjas rojas', 46, 2022, 149000, 47810),
    ('TBA-4004', '8632940404004', ('Hyundai', 'County Minibús'), 'Blanco con franjas rojas', 28, 2019, 76000, 112600),
    ('TBA-5005', '8632940405005', ('Isuzu', 'NQR Buseta'), 'Blanco con franjas verdes', 32, 2023, 83000, 29700),
]
vehicles = {}
for i, (plate, imei, (bn, mn), color, seats, year, value, odo0) in enumerate(VEH):
    v = Vehicle.create({
        'model_id': vmodel(bn, mn).id, 'license_plate': plate, 'gps_imei': imei,
        'vin_sn': 'UTA%s%02d%07d' % (str(year)[2:], i + 1, 4210000 + i * 137),
        'driver_id': drivers[i].id, 'color': color, 'seats': seats, 'doors': 2, 'model_year': str(year),
        'acquisition_date': '%d-03-%02d' % (year, 10 + i), 'car_value': value, 'fuel_type': 'diesel',
        'transmission': 'manual', 'horsepower': 210 + i * 10, 'power': 150 + i * 8,
        'state_id': state_reg.id, 'tag_ids': [(6, 0, [tag_bus.id, tag_sim.id])],
        'description': '<p>%s Bus del servicio de transporte universitario de la UTA (Ambato).</p>' % SIM})
    vehicles[plate] = dict(rec=v, odo0=odo0, km=0.0, last=None)

# mantenimientos, SOAT y odómetro (mejor esfuerzo: no deben bloquear el resto)
try:
    with env.cr.savepoint():
        ST = env['fleet.service.type']
        st_oil = ST.create({'name': 'Cambio de aceite y filtros', 'category': 'service'})
        st_brk = ST.create({'name': 'Revisión de frenos', 'category': 'service'})
        st_prev = ST.create({'name': 'Mantenimiento preventivo 10.000 km', 'category': 'service'})
        st_soat = ST.create({'name': 'SOAT (Seguro Obligatorio de Accidentes de Tránsito)', 'category': 'contract'})
        vendor = Partner.create({'name': 'Taller Automotriz Huachi (ficticio)', 'city': 'Ambato', 'is_company': True,
                                 'comment': SIM + ' Proveedor ficticio.'})
        insurer = Partner.create({'name': 'Aseguradora Andina (ficticia)', 'city': 'Quito', 'is_company': True,
                                  'comment': SIM + ' Aseguradora ficticia.'})
        for k, (plate, vd) in enumerate(vehicles.items()):
            v = vd['rec']
            for j, (stype, amount, days_ago) in enumerate(((st_oil, 185.0, 70), (st_brk, 240.0, 45), (st_prev, 420.0, 20))):
                env['fleet.vehicle.log.services'].create({
                    'vehicle_id': v.id, 'service_type_id': stype.id, 'amount': amount, 'vendor_id': vendor.id,
                    'date': (datetime(2026, 11, 28) - timedelta(days=days_ago + k * 3)).date(),
                    'description': SIM + ' Servicio de mantenimiento programado.', 'state': 'done'})
            env['fleet.vehicle.log.contract'].create({
                'vehicle_id': v.id, 'cost_subtype_id': st_soat.id, 'insurer_id': insurer.id,
                'ins_ref': 'SOAT-2026-%04d' % (4100 + k), 'start_date': '2026-03-01', 'expiration_date': '2027-02-28',
                'amount': 310.0, 'cost_frequency': 'yearly', 'cost_generated': 0.0})
        log('  Mantenimientos y SOAT creados.')
except Exception as e:
    log('  AVISO: no se crearon mantenimientos/SOAT:', str(e)[:160])
env.cr.commit()


# ============================================================ 4. recorridos
def local(day, hhmm):
    h, m = map(int, hhmm.split(':'))
    return datetime(day.year, day.month, day.day, h, m)


def make_trip(plate, code, dirn, local_start, scen, state='completed', cutoff=None, note=None):
    vd = vehicles[plate]
    veh, rt = vd['rec'], RT[code]
    route = rt['route']
    sched_start = local_start + UTC_OFFSET
    D = rt[dirn]['D']
    vals = {
        'vehicle_id': veh.id, 'driver_id': veh.driver_id.id, 'route_id': route.id,
        'date': local_start.date(), 'scheduled_start_time': sched_start,
        'scheduled_end_time': sched_start + timedelta(minutes=D),
        'trip_direction': 'outbound' if dirn == 'out' else 'inbound', 'state': state,
    }
    sim = None
    if state in ('completed', 'in_progress'):
        sim = simulate(RT[code], dirn, sched_start, scen, cutoff)
        vals['actual_start_time'] = sim['start']
        if state == 'completed':
            vals['actual_end_time'] = sim['end']
    text = note or (NOTES[scen][0] % rng.choice(CAUSES_DELAY) if '%s' in NOTES[scen][0] else NOTES[scen][0])
    vals['notes'] = '%s %s' % (SIM, text)
    trip = Trip.create(vals)
    if dirn == 'in':                                        # horarios previstos del retorno (orden inverso)
        order = [s.id for s in rt['in']['stops']]
        for chk in trip.stop_check_ids:
            chk.scheduled_time = sched_start + timedelta(minutes=rt['in']['offs'][order.index(chk.stop_id.id)])
    if sim and sim['pts']:
        km = calculate_total_path_distance([(p[1], p[2]) for p in sim['pts']])
        trip.write({'point_ids': [(0, 0, {'vehicle_id': veh.id, 'timestamp': t, 'latitude': la, 'longitude': lo,
                                           'speed': sp, 'is_valid': ok}) for t, la, lo, sp, ok in sim['pts']],
                    'actual_distance': km})
        vd['km'] += km
        if vd['last'] is None or sim['pts'][-1][0] >= vd['last'][0]:
            vd['last'] = sim['pts'][-1]
    if state == 'completed' and sim:
        trip.action_analyze_trip()
    elif state == 'in_progress' and sim:                    # paradas ya visitadas hasta "ahora"
        order = [s.id for s in rt[dirn]['stops']]
        for chk in trip.stop_check_ids:
            k = order.index(chk.stop_id.id)
            if k in sim['visits'] and sim['A'][k] <= cutoff:
                dl = sim['delay'][k]
                chk.write({'status': 'delayed' if dl > 0 else 'visited', 'actual_arrival_time': sim['A'][k],
                           'delay_minutes': max(0.0, round(dl, 1)),
                           'min_distance_meters': round(rt[dirn]['arcs'][k][1], 2)})
    return trip


now_utc = datetime.utcnow().replace(microsecond=0)
now_local = now_utc - UTC_OFFSET
today = now_local.date()
first_day = datetime(2026, 11, 4).date()
hist_days = []
d_ = first_day
while d_ < today:
    if d_.weekday() < 5:
        hist_days.append(d_)
    d_ += timedelta(days=1)
log('Simulando %d días laborables (%s → %s)...' % (len(hist_days), hist_days[0], hist_days[-1]))

counts = {}
cancelled_n = 0
for di, day in enumerate(hist_days):
    for plate, code, dirn, hhmm in TIMETABLE:
        key = (day.isoformat(), plate, hhmm)
        if key in CANCELLED:
            make_trip(plate, code, dirn, local(day, hhmm), 'compliant', state='cancelled', note=CANCELLED[key])
            cancelled_n += 1
            continue
        scen = pick_scenario(di, len(hist_days), int(hhmm[:2]), code)
        counts[scen] = counts.get(scen, 0) + 1
        make_trip(plate, code, dirn, local(day, hhmm), scen)
    env.cr.commit()
    log('  %s listo (%d recorridos acumulados)' % (day, Trip.search_count([('notes', 'like', SIM)])))

# --- hoy: recorridos terminados en la mañana + 2 recorridos EN CURSO ahora mismo
log('Recorridos de hoy (%s) y en curso...' % today)
if today.weekday() < 6:
    for plate, code, dirn, hhmm in SATURDAY:
        ls = local(today, hhmm)
        if ls + timedelta(minutes=RT[code][dirn]['D'] + 10) < now_local:
            scen = rng.choice(['compliant', 'compliant', 'delayed'])
            counts[scen] = counts.get(scen, 0) + 1
            make_trip(plate, code, dirn, ls, scen)
LIVE = [('TBA-2002', 'UTA-R01', 'out', 17, 'delayed'), ('TBA-4004', 'UTA-R02', 'out', 22, 'compliant')]
for plate, code, dirn, minutes_ago, scen in LIVE:
    ls = (now_local - timedelta(minutes=minutes_ago)).replace(second=0)
    make_trip(plate, code, dirn, ls, scen, state='in_progress', cutoff=now_utc,
              note='Recorrido EN CURSO (simulación en vivo). %s' % ('Leve retraso por tráfico.' if scen == 'delayed' else 'Marcha a tiempo.'))
# --- próximo día laborable: recorridos programados (borrador)
nxt = today + timedelta(days=1)
while nxt.weekday() >= 5:
    nxt += timedelta(days=1)
for plate, code, dirn, hhmm in TIMETABLE:
    make_trip(plate, code, dirn, local(nxt, hhmm), 'compliant', state='draft',
              note='Recorrido programado para %s (pendiente de ejecución).' % nxt.strftime('%d/%m/%Y'))
env.cr.commit()
log('Recorridos creados. Escenarios:', counts, '| cancelados:', cancelled_n)

# ============================================================ 5. incidencias manuales (las que el motor no genera)
log('Registrando incidencias manuales...')
completed = Trip.search([('notes', 'like', SIM), ('state', '=', 'completed')])
for trip in completed.filtered(lambda t: t.point_ids and 'falla mecánica' in (t.notes or '')):
    pts = trip.point_ids.sorted('timestamp')
    last = pts[-1]
    Incident.create([{
        'name': 'Recorrido incompleto: bus detenido por falla mecánica', 'trip_id': trip.id,
        'incident_type': 'incomplete_trip', 'severity': 'high', 'timestamp': last.timestamp,
        'latitude': last.latitude, 'longitude': last.longitude,
        'description': 'El bus quedó inmovilizado antes de completar el recorrido; las paradas restantes no fueron atendidas y se coordinó un bus de reemplazo.'}, {
        'name': 'Falla mecánica reportada por el conductor', 'trip_id': trip.id,
        'incident_type': 'accident', 'severity': 'high', 'timestamp': last.timestamp,
        'latitude': last.latitude, 'longitude': last.longitude,
        'description': 'Pérdida de potencia y sobrecalentamiento. Unidad enviada a taller para diagnóstico.'}])
candidates = completed.filtered(lambda t: t.point_ids and t.compliance_status in ('compliant', 'delayed'))
for trip in rng.sample(list(candidates), 14):
    title, sev, desc = rng.choice(OTHER_INCIDENTS)
    pts = trip.point_ids.sorted('timestamp')
    p = pts[len(pts) // 2]
    Incident.create({'name': title, 'trip_id': trip.id, 'incident_type': 'other', 'severity': sev,
                     'timestamp': p.timestamp, 'latitude': p.latitude, 'longitude': p.longitude,
                     'description': desc})
env.cr.commit()

# ============================================================ 6. posición actual y odómetro de los buses
log('Actualizando posición actual y odómetro...')
Odo = env['fleet.vehicle.odometer']
for plate, vd in vehicles.items():
    v, last = vd['rec'], vd['last']
    if last:
        v.write({'last_latitude': last[1], 'last_longitude': last[2], 'last_speed': last[3],
                 'last_gps_update': last[0], 'traccar_status': 'simulado'})
    for k, (dt_, share) in enumerate((('2026-11-01', 0.0), ('2026-11-08', 0.25), ('2026-11-15', 0.5),
                                      ('2026-11-22', 0.78), (today.isoformat(), 1.0))):
        Odo.create({'vehicle_id': v.id, 'date': dt_, 'driver_id': v.driver_id.id,
                    'value': round(vd['odo0'] + vd['km'] * share, 0)})
env.cr.commit()

# ============================================================ 7. métricas e indicadores
log('Calculando resúmenes de métricas...')
Summary = env['transport.metrics.summary']
specs = [{'name': 'Auditoría global del servicio, nov-2026 (datos simulados)',
          'date_from': hist_days[0], 'date_to': today}]
for code in RT:
    specs.append({'name': 'Ruta %s, nov-2026 (datos simulados)' % code, 'date_from': hist_days[0],
                  'date_to': today, 'route_id': RT[code]['route'].id})
weeks = {}
for d in hist_days:
    weeks.setdefault(d.isocalendar()[1], []).append(d)
for n_, (_wk, days) in enumerate(sorted(weeks.items()), 1):
    specs.append({'name': 'Semana %d (%s al %s) (datos simulados)' % (n_, days[0].strftime('%d/%m'), days[-1].strftime('%d/%m')),
                  'date_from': days[0], 'date_to': days[-1]})
for plate, vd in vehicles.items():
    specs.append({'name': 'Vehículo %s, nov-2026 (datos simulados)' % plate, 'date_from': hist_days[0],
                  'date_to': today, 'vehicle_id': vd['rec'].id})
for vals in specs:
    s = Summary.create(vals)
    s.action_compute_all_metrics()
env.cr.commit()

# ============================================================ resumen final
log('=' * 70)
log('RESUMEN')
log('Vehículos:', Vehicle.search_count([('tag_ids', 'in', tag_sim.ids)]), '| conductores:', len(drivers))
for st in ('completed', 'in_progress', 'draft', 'cancelled'):
    log('  Recorridos %-11s %d' % (st, Trip.search_count([('notes', 'like', SIM), ('state', '=', st)])))
log('  Puntos GPS:', env['transport.trip.point'].search_count([('trip_id.notes', 'like', SIM)]))
log('  Paradas controladas:', env['transport.trip.stop.check'].search_count([('trip_id.notes', 'like', SIM)]))
for t_, lbl in env['transport.trip.incident']._fields['incident_type'].selection:
    log('  Incidencias %-38s %d' % (lbl, Incident.search_count([('incident_type', '=', t_), ('trip_id.notes', 'like', SIM)])))
for c_, lbl in Trip._fields['compliance_status'].selection:
    log('  Evaluación %-30s %d' % (lbl, Trip.search_count([('notes', 'like', SIM), ('compliance_status', '=', c_)])))
g = Summary.search([('name', 'like', 'Auditoría global')], limit=1)
log('  GLOBAL -> cumplimiento %.1f%% | puntualidad %.1f%% | retraso prom %.1f min | paradas %.1f%% | desvíos %.1f%% | dif.dist %.2f km | duración %.1f min | incid/viaje %.2f' % (
    g.m1_route_compliance_rate, g.m2_punctuality_rate, g.m3_avg_delay_minutes, g.m4_stops_compliance_rate,
    g.m5_deviation_rate, g.m6_avg_distance_diff, g.m7_avg_duration_minutes, g.m8_incident_frequency))
env.cr.commit()
log('LISTO.')
