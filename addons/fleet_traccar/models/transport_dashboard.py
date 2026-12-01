# -*- coding: utf-8 -*-
"""Datos del panel de inicio de Transporte UTA.

Todo se calcula en el momento a partir de los registros almacenados (recorridos,
paradas controladas, puntos GPS e incidencias): ningun valor es estatico. Cada
indicador de servicio se compara con el periodo anterior de igual duracion.
"""
import json
from datetime import timedelta

from odoo import api, fields, models

from .ui_helpers import local_dt

ROUTE_COLORS = ['#2f6fb8', '#8b5e34', '#6b7a1f', '#b45f06', '#4b5563', '#7c3a3a', '#0f766e', '#a16207']
BOARD_PAGE = 40
BOARD_MAX = 400
MAP_PATH_BUDGET = 2400           # puntos de trazado que se envian al mapa del panel, repartidos entre las rutas
MAP_VEHICLE_CAP = 600
GPS_HEAVY_POINTS = 1500000       # sobre este volumen no se calculan huecos/saltos en vivo
PERIODS = (7, 14, 30)
JUMP_SPEED_MS = 33.3          # ~120 km/h entre dos posiciones consecutivas = salto GPS
GAP_SECONDS = 600             # mismo umbral del motor de deteccion (10 min sin senal)


class TransportDashboard(models.AbstractModel):
    _name = 'transport.dashboard'
    _description = 'Datos del panel de inicio de Transporte'

    # ------------------------------------------------------------------ utilidades
    @api.model
    def _local_today(self):
        return local_dt(self, fields.Datetime.now()).date()

    @api.model
    def _iso(self, dt):
        return fields.Datetime.to_string(dt) if dt else False

    @api.model
    def _kpi(self, value, prev, better, unit=''):
        """Valor + valor previo + sentido en que mejora (up / down)."""
        return {'value': value, 'prev': prev, 'better': better, 'unit': unit}

    # ------------------------------------------------------------------ KPIs
    @api.model
    def _service_kpis(self, d_from, d_to, route_id=None):
        Trip = self.env['transport.trip']
        domain = [('state', '=', 'completed'), ('date', '>=', d_from), ('date', '<=', d_to)]
        if route_id:
            domain.append(('route_id', '=', route_id))
        trips = Trip.search(domain)
        n = len(trips)
        if not n:
            return None
        compliant = len(trips.filtered(lambda t: t.compliance_status == 'compliant'))
        delays = [t.delay_minutes for t in trips if t.delay_minutes > 0]
        checks = trips.mapped('stop_check_ids')
        visited = len(checks.filtered(lambda c: c.status in ('visited', 'delayed')))
        return {
            'trips': n,
            'punctuality': round(compliant * 100.0 / n, 1),
            'avg_delay': round(sum(delays) / len(delays), 1) if delays else 0.0,
            'stops': round(visited * 100.0 / len(checks), 1) if checks else 100.0,
            'deviations': len(trips.filtered('has_deviations')),
            'incidents': self.env['transport.trip.incident'].search_count([('trip_id', 'in', trips.ids)]),
            'trip_ids': trips.ids,
        }

    @api.model
    def _ops(self, d_from, d_to, route_id=None):
        """Cifras de operacion del periodo: flota, kilometraje, cumplimiento, rendimiento por ruta e incidencias por tipo."""
        Trip = self.env['transport.trip']
        base = [('date', '>=', d_from), ('date', '<=', d_to)]
        if route_id:
            base.append(('route_id', '=', route_id))
        done = base + [('state', '=', 'completed')]
        total = Trip.search_count(done)
        agg = Trip.read_group(done, ['actual_distance:sum', 'duration_real_minutes:avg'], [])
        agg = agg[0] if agg else {}
        ok = Trip.search_count(done + [('compliance_status', 'in', ('compliant', 'delayed'))])

        by_route_total = {g['route_id'][0]: g['route_id_count'] for g in Trip.read_group(done, ['route_id'], ['route_id']) if g['route_id']}
        by_route_ok = {g['route_id'][0]: g['route_id_count'] for g in
                       Trip.read_group(done + [('compliance_status', '=', 'compliant')], ['route_id'], ['route_id']) if g['route_id']}
        routes = {r['id']: r for r in self._routes_index()}
        perf = []
        for rid, n in by_route_total.items():
            r = routes.get(rid)
            if not r:
                continue
            perf.append({'id': rid, 'code': r['code'], 'name': r['name'], 'color': r['color'], 'trips': n,
                         'punctuality': round(by_route_ok.get(rid, 0) * 100.0 / n, 1)})
        perf.sort(key=lambda x: (x['punctuality'], -x['trips']))

        inc_domain = [('trip_id.date', '>=', d_from), ('trip_id.date', '<=', d_to)]
        if route_id:
            inc_domain.append(('route_id', '=', route_id))
        mix = {g['incident_type']: g['incident_type_count']
               for g in self.env['transport.trip.incident'].read_group(inc_domain, ['incident_type'], ['incident_type'])}

        Vehicle = self.env['fleet.vehicle']
        try:
            from .geo_utils import get_configured_map_web_url
            live_map_url = get_configured_map_web_url(self.env)
        except Exception:
            live_map_url = ''
        return {
            'vehicles': Vehicle.search_count([]),
            'vehicles_online': Vehicle.search_count([('traccar_status', '=', 'online')]),
            'km': round(agg.get('actual_distance') or 0.0, 1),
            'avg_duration': round(agg.get('duration_real_minutes') or 0.0, 1),
            'route_compliance': round(ok * 100.0 / total, 1) if total else None,
            'routes_perf': perf[:8],
            'routes_perf_total': len(perf),
            'incident_mix': mix,
            'live_map_url': live_map_url,
        }

    @api.model
    def _gps_kpis(self, d_from, d_to, route_id=None):
        cr = self.env.cr
        rsql = ' AND t.route_id = %s' if route_id else ''
        rargs = (route_id,) if route_id else ()
        cr.execute("""
            SELECT count(*), count(*) FILTER (WHERE p.is_valid)
              FROM transport_trip_point p
              JOIN transport_trip t ON t.id = p.trip_id
             WHERE t.state = 'completed' AND t.date BETWEEN %s AND %s""" + rsql + """
        """, (d_from, d_to) + rargs)
        total, valid = cr.fetchone()
        if total and total > GPS_HEAVY_POINTS:
            return {'points': total, 'valid': round((valid or 0) * 100.0 / total, 2), 'gaps': None, 'jumps': None}
        cr.execute("""
            WITH s AS (
                SELECT p.latitude, p.longitude, p.timestamp AS ts,
                       LAG(p.latitude) OVER w AS plat, LAG(p.longitude) OVER w AS plon,
                       LAG(p.timestamp) OVER w AS pts
                  FROM transport_trip_point p
                  JOIN transport_trip t ON t.id = p.trip_id
                 WHERE t.state = 'completed' AND t.date BETWEEN %s AND %s""" + rsql + """
                WINDOW w AS (PARTITION BY p.trip_id ORDER BY p.timestamp)
            )
            SELECT
              count(*) FILTER (WHERE EXTRACT(EPOCH FROM (ts - pts)) > %s),
              count(*) FILTER (WHERE EXTRACT(EPOCH FROM (ts - pts)) > 0 AND
                  sqrt(power((latitude - plat) * 110574.0, 2) +
                       power((longitude - plon) * 111320.0 * cos(radians(latitude)), 2))
                  / EXTRACT(EPOCH FROM (ts - pts)) > %s)
              FROM s WHERE pts IS NOT NULL
        """, (d_from, d_to) + rargs + (GAP_SECONDS, JUMP_SPEED_MS))
        gaps, jumps = cr.fetchone()
        return {
            'points': total or 0,
            'valid': round((valid or 0) * 100.0 / total, 2) if total else None,
            'gaps': gaps or 0,
            'jumps': jumps or 0,
        }

    # ------------------------------------------------------------------ buses en curso
    @api.model
    def _live_trips(self, route_id=None, limit=6):
        """Recorridos en curso, los mas atrasados primero. Devuelve (detalle de los primeros `limit`, total, con retraso)."""
        domain = [('state', '=', 'in_progress')] + ([('route_id', '=', route_id)] if route_id else [])
        trips = self.env['transport.trip'].search(domain)
        ranked = sorted(trips, key=lambda t: (-t.current_delay_minutes, t.scheduled_start_time or fields.Datetime.now()))
        out = []
        for t in ranked[:limit]:
            stops, pos, delay_now = t._ui_stops_and_progress()
            veh = t.vehicle_id
            out.append({
                'id': t.id, 'name': t.name, 'direction': t.trip_direction,
                'route_id': t.route_id.id, 'route_code': t.route_id.code, 'route_name': t.route_id.name,
                'vehicle_id': veh.id, 'vehicle': veh.license_plate or veh.name,
                'driver': t.driver_id.name or '', 'delay': round(delay_now, 1),
                'sched_start': self._iso(t.scheduled_start_time), 'sched_end': self._iso(t.scheduled_end_time),
                'actual_start': self._iso(t.actual_start_time),
                'stops': [{'id': s['id'], 'name': s['name'], 'status': s['status'], 'delay': s['delay'],
                           'sched': self._iso(s['sched']), 'actual': self._iso(s['actual'])} for s in stops],
                'pos': round(pos or 0.0, 3),
                'lat': veh.last_latitude, 'lon': veh.last_longitude, 'speed': veh.last_speed,
                'last_ts': self._iso(veh.last_gps_update),
            })
        delayed = sum(1 for t in ranked if t.current_delay_minutes > 0)
        index = {t.vehicle_id.id: {'trip_id': t.id, 'route_code': t.route_id.code, 'delay': t.current_delay_minutes} for t in ranked}
        return out, len(ranked), delayed, index

    # ------------------------------------------------------------------ tabla del dia
    @api.model
    def _board(self, board_date, route_id=None, limit=BOARD_PAGE, flt='all', q=''):
        Trip = self.env['transport.trip']
        limit = max(10, min(int(limit or BOARD_PAGE), BOARD_MAX))
        rdom = [('route_id', '=', route_id)] if route_id else []
        if board_date:
            day = fields.Date.to_date(board_date)
        else:
            day = self._local_today()
            if not Trip.search_count([('date', '=', day)] + rdom):          # sin recorridos hoy: ultimo dia con datos
                last = Trip.search([('date', '<=', day)] + rdom, order='date desc', limit=1)
                day = last.date or day
        prev_day = Trip.search([('date', '<', day)] + rdom, order='date desc', limit=1).date
        next_day = Trip.search([('date', '>', day)] + rdom, order='date asc', limit=1).date
        base = [('date', '=', day)] + rdom

        # resumen del dia (excluyente): a tiempo / con retraso / parada omitida / en curso / programados / cancelados
        done = base + [('state', '=', 'completed')]
        missed_dom = done + [('stop_check_ids.status', '=', 'missed')]
        n_missed = Trip.search_count(missed_dom)
        n_done = Trip.search_count(done)
        n_delayed = Trip.search_count(done + [('delay_minutes', '>', 0), ('stop_check_ids.status', '!=', 'missed')]) if n_done else 0
        late_live = Trip.search(base + [('state', '=', 'in_progress')]).filtered(lambda t: t.current_delay_minutes > 0)
        summary = {
            'ok': max(0, n_done - n_missed - n_delayed),
            'delayed': n_delayed, 'missed': n_missed,
            'live': Trip.search_count(base + [('state', '=', 'in_progress')]),
            'live_late': len(late_live),
            'scheduled': Trip.search_count(base + [('state', '=', 'draft')]),
            'cancelled': Trip.search_count(base + [('state', '=', 'cancelled')]),
            'deviations': Trip.search_count(base + [('has_deviations', '=', True)]),
            'total': Trip.search_count(base),
        }

        domain = list(base)
        if flt == 'live':
            domain += [('state', '=', 'in_progress')]
        elif flt == 'delayed':
            domain += ['|', '&', ('state', '=', 'completed'), ('delay_minutes', '>', 0), ('id', 'in', late_live.ids)]
        elif flt == 'missed':
            domain = missed_dom
        elif flt == 'deviation':
            domain += [('has_deviations', '=', True)]
        q = (q or '').strip()
        if q:
            domain += ['|', '|', '|', ('route_id.code', 'ilike', q), ('route_id.name', 'ilike', q),
                       ('vehicle_id.license_plate', 'ilike', q), ('driver_id.name', 'ilike', q)]
        total = Trip.search_count(domain)
        rows = []
        for t in Trip.search(domain, order='scheduled_start_time, id', limit=limit):
            checks = t.stop_check_ids
            missed = len(checks.filtered(lambda c: c.status == 'missed'))
            rows.append({
                'id': t.id, 'name': t.name, 'direction': t.trip_direction,
                'route_code': t.route_id.code, 'route_name': t.route_id.name,
                'vehicle': t.vehicle_id.license_plate or t.vehicle_id.name, 'driver': t.driver_id.name or '',
                'sched_start': self._iso(t.scheduled_start_time), 'sched_end': self._iso(t.scheduled_end_time),
                'actual_start': self._iso(t.actual_start_time), 'actual_end': self._iso(t.actual_end_time),
                'state': t.state, 'compliance': t.compliance_status,
                'delay': t.current_delay_minutes, 'missed': missed, 'deviation': bool(t.has_deviations),
                'stops_done': len(checks.filtered(lambda c: c.status in ('visited', 'delayed'))),
                'stops_total': len(checks), 'incidents': len(t.incident_ids),
            })
        return {'date': fields.Date.to_string(day), 'prev': fields.Date.to_string(prev_day) if prev_day else False,
                'next': fields.Date.to_string(next_day) if next_day else False, 'rows': rows, 'total': total,
                'limit': limit, 'filter': flt, 'q': q, 'summary': summary}

    # ------------------------------------------------------------------ mapa
    @api.model
    def _route_color(self, route_id):
        return ROUTE_COLORS[route_id % len(ROUTE_COLORS)]

    @api.model
    def _routes_index(self):
        """Indice ligero de todas las rutas (para el selector con buscador)."""
        return [{'id': r.id, 'code': r.code, 'name': r.name, 'color': self._route_color(r.id)}
                for r in self.env['transport.route'].search([], order='code')]

    @api.model
    def _map(self, route_id, live_index):
        Route = self.env['transport.route']
        routes_all = Route.search([])
        n = len(routes_all)
        budget = max(20, MAP_PATH_BUDGET // max(n, 1))
        routes = []
        for r in routes_all:
            selected = bool(route_id) and r.id == route_id
            if n > 150 and not selected:
                continue                                        # con cientos de rutas solo se dibuja la elegida
            try:
                path = json.loads(r.reference_coordinates or '[]')
            except ValueError:
                path = []
            cap = 400 if selected else budget
            step = max(1, len(path) // cap)
            path = path[::step] + ([path[-1]] if path and (len(path) - 1) % step else [])
            routes.append({
                'id': r.id, 'code': r.code, 'name': r.name, 'color': self._route_color(r.id), 'path': path,
                'stops': ([{'name': s.name, 'lat': s.latitude, 'lon': s.longitude, 'seq': s.sequence}
                           for s in r.stop_ids.sorted('sequence')] if selected else []),
            })
        Vehicle = self.env['fleet.vehicle']
        vdom = [('last_latitude', '!=', 0)]
        if route_id:
            vdom.append(('id', 'in', list(live_index)))        # con una ruta elegida, solo sus buses
        total = Vehicle.search_count(vdom)
        vehicles = []
        for v in Vehicle.search(vdom, order='last_gps_update desc', limit=MAP_VEHICLE_CAP):
            lt = live_index.get(v.id)
            vehicles.append({
                'id': v.id, 'plate': v.license_plate or v.name, 'lat': v.last_latitude, 'lon': v.last_longitude,
                'speed': v.last_speed, 'ts': self._iso(v.last_gps_update),
                'live': bool(lt), 'trip_id': lt['trip_id'] if lt else False, 'route_code': lt['route_code'] if lt else '',
                'late': bool(lt and lt['delay'] > 0),
            })
        return {'routes': routes, 'vehicles': vehicles, 'vehicles_total': total, 'routes_total': n}

    # ------------------------------------------------------------------ graficos
    @api.model
    def _charts(self, d_from, d_to, route_id=None):
        """Series agregadas para los gráficos del panel (pastel, líneas diarias y barras por bus)."""
        Trip = self.env['transport.trip']
        Incident = self.env['transport.trip.incident']
        domain = [('state', '=', 'completed'), ('date', '>=', d_from), ('date', '<=', d_to)]
        if route_id:
            domain.append(('route_id', '=', route_id))
        trips = Trip.search(domain, order='date asc, id asc')

        comp = {'compliant': 0, 'delayed': 0, 'non_compliant': 0}
        by_day = {}
        cur_d = d_from
        while cur_d <= d_to:
            key = fields.Date.to_string(cur_d)
            by_day[key] = {
                'date': key,
                'label': cur_d.strftime('%d/%m'),
                'total': 0,
                'compliant': 0,
                'delayed': 0,
                'non_compliant': 0,
                'incidents': 0,
            }
            cur_d += timedelta(days=1)

        by_veh = {}
        for t in trips:
            st = t.compliance_status if t.compliance_status in comp else 'non_compliant'
            comp[st] += 1
            dkey = fields.Date.to_string(t.date)
            if dkey in by_day:
                by_day[dkey]['total'] += 1
                by_day[dkey][st] += 1
            plate = (t.vehicle_id.license_plate or t.vehicle_id.name or 'Sin placa')
            row = by_veh.setdefault(t.vehicle_id.id, {
                'plate': plate,
                'compliant': 0,
                'delayed': 0,
                'non_compliant': 0,
                'total': 0,
            })
            row[st] += 1
            row['total'] += 1

        if trips:
            inc_groups = Incident.read_group(
                [('trip_id', 'in', trips.ids)],
                ['trip_id'],
                ['trip_id'],
            )
            inc_by_trip = {g['trip_id'][0]: g['trip_id_count'] for g in inc_groups if g['trip_id']}
            for t in trips:
                dkey = fields.Date.to_string(t.date)
                if dkey in by_day:
                    by_day[dkey]['incidents'] += inc_by_trip.get(t.id, 0)

        veh_list = sorted(by_veh.values(), key=lambda x: (-x['total'], x['plate']))[:10]
        return {
            'compliance': comp,
            'daily': list(by_day.values()),
            'by_vehicle': veh_list,
        }

    # ------------------------------------------------------------------ entrada principal
    @api.model
    def get_data(self, days=7, board_date=None, route_id=None, board_limit=BOARD_PAGE, board_filter='all', board_q=''):
        days = int(days or 7)
        route_id = int(route_id) if route_id else None
        days = days if days in PERIODS else 7
        today = self._local_today()
        d_to, d_from = today, today - timedelta(days=days - 1)
        p_to, p_from = d_from - timedelta(days=1), d_from - timedelta(days=days)

        cur, prev = self._service_kpis(d_from, d_to, route_id), self._service_kpis(p_from, p_to, route_id)
        g_cur, g_prev = self._gps_kpis(d_from, d_to, route_id), self._gps_kpis(p_from, p_to, route_id)

        def pick(key):
            return (cur or {}).get(key), (prev or {}).get(key)

        service = {
            'trips': (cur or {}).get('trips', 0),
            'punctuality': self._kpi(*pick('punctuality'), better='up', unit='%'),
            'avg_delay': self._kpi(*pick('avg_delay'), better='down', unit='min'),
            'stops': self._kpi(*pick('stops'), better='up', unit='%'),
            'deviations': self._kpi(*pick('deviations'), better='down'),
            'incidents': self._kpi(*pick('incidents'), better='down'),
        }
        live, live_total, live_delayed, live_index = self._live_trips(route_id)
        last_point = self.env['fleet.vehicle'].search([('last_gps_update', '!=', False)],
                                                      order='last_gps_update desc', limit=1)
        gps = {
            'points': g_cur['points'],
            'valid': self._kpi(g_cur['valid'], g_prev['valid'], better='up', unit='%'),
            'gaps': self._kpi(g_cur['gaps'], g_prev['gaps'], better='down'),
            'jumps': self._kpi(g_cur['jumps'], g_prev['jumps'], better='down'),
            'last_ts': self._iso(last_point.last_gps_update),
            'last_vehicle': last_point.license_plate or last_point.name or '',
        }

        recent = []
        for i in self.env['transport.trip.incident'].search([('route_id', '=', route_id)] if route_id else [], order='timestamp desc', limit=8):
            recent.append({
                'id': i.id, 'name': i.name, 'type': i.incident_type, 'severity': i.severity,
                'timestamp': self._iso(i.timestamp), 'route_code': i.route_id.code,
                'vehicle': i.vehicle_id.license_plate or i.vehicle_id.name, 'trip_id': i.trip_id.id,
            })

        return {
            'period': days,
            'range': {'from': fields.Date.to_string(d_from), 'to': fields.Date.to_string(d_to)},
            'now': self._iso(fields.Datetime.now()),
            'simulated': bool(self.env['transport.trip'].search_count([('notes', 'ilike', '[DATO SIMULADO]')])),
            'service': service, 'gps': gps,
            'live': live, 'live_total': live_total, 'live_delayed': live_delayed,
            'board': self._board(board_date, route_id, board_limit, board_filter, board_q),
            'route_id': route_id, 'routes_index': self._routes_index(),
            'incidents': recent,
            'ops': self._ops(d_from, d_to, route_id),
            'charts': self._charts(d_from, d_to, route_id),
            'map': self._map(route_id, live_index),
        }
