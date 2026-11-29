# -*- coding: utf-8 -*-
"""Capa de presentacion del modulo: etiquetas legibles, linea de paradas y marcos de mapa.

No cambia datos ni reglas de negocio: solo campos calculados (sin almacenar) que
usan las vistas reorganizadas.
"""
import urllib.parse
from datetime import timedelta

from odoo import api, fields, models

from .ui_helpers import clean_stop_name, map_frame_html, stop_line_html, without_compact


def _hm(record, dt):
    """Hora local del usuario (HH:MM) de una fecha UTC de la base."""
    return fields.Datetime.context_timestamp(record, dt).strftime('%H:%M') if dt else ''


class TransportTripUI(models.Model):
    _inherit = 'transport.trip'

    sched_time_label = fields.Char(string='Programada', compute='_compute_ui_labels')
    actual_time_label = fields.Char(string='Real', compute='_compute_ui_labels')
    deviation_label = fields.Char(string='Desvío', compute='_compute_ui_labels')
    stop_line_html = fields.Html(string='Avance por paradas', compute='_compute_stop_line_html', sanitize=False)
    current_delay_minutes = fields.Float(string='Retraso (min)', compute='_compute_current_delay', digits=(6, 1))
    has_missed_stops = fields.Boolean(string='Con paradas omitidas', compute='_compute_has_missed_stops')

    @api.depends('stop_check_ids.status')
    def _compute_has_missed_stops(self):
        for trip in self:
            trip.has_missed_stops = any(c.status == 'missed' for c in trip.stop_check_ids)

    @api.depends('state', 'delay_minutes', 'stop_check_ids.status', 'stop_check_ids.delay_minutes',
                 'stop_check_ids.actual_arrival_time')
    def _compute_current_delay(self):
        """Retraso al terminar; mientras el bus esta en curso, el de la ultima parada atendida."""
        for trip in self:
            if trip.state == 'in_progress':
                done = trip.stop_check_ids.filtered(lambda c: c.status in ('visited', 'delayed') and c.actual_arrival_time)
                last = done.sorted('actual_arrival_time')[-1:] if done else done
                trip.current_delay_minutes = last.delay_minutes if last else 0.0
            else:
                trip.current_delay_minutes = trip.delay_minutes

    @api.depends('scheduled_start_time', 'actual_start_time', 'has_deviations')
    def _compute_ui_labels(self):
        for trip in self:
            trip.sched_time_label = _hm(trip, trip.scheduled_start_time) or False
            trip.actual_time_label = _hm(trip, trip.actual_start_time) or False
            trip.deviation_label = 'Desvío de ruta' if trip.has_deviations else False

    def _ui_stops_and_progress(self):
        """Paradas en orden de recorrido y posicion estimada del bus (solo en curso).

        :return: (lista de dicts, posicion o None, retraso actual en minutos)
        """
        self.ensure_one()
        now = fields.Datetime.now()
        checks = self.stop_check_ids.sorted('sequence', reverse=(self.trip_direction == 'inbound'))
        stops, last_done, delay_now = [], -1, 0.0
        for i, c in enumerate(checks):
            if c.status in ('visited', 'delayed', 'missed'):
                last_done = i
                if c.status != 'missed':
                    delay_now = c.delay_minutes or 0.0
            if c.status == 'missed':
                meta = 'omitida'
            elif c.status == 'delayed':
                meta = '%s · +%s min' % (_hm(self, c.actual_arrival_time), ('%.1f' % (c.delay_minutes or 0)).rstrip('0').rstrip('.'))
            elif c.status == 'visited':
                meta = _hm(self, c.actual_arrival_time)
            else:
                meta = _hm(self, c.scheduled_time)
            stops.append({
                'id': c.id, 'name': clean_stop_name(c.stop_id.name), 'status': c.status, 'delay': c.delay_minutes or 0.0,
                'sched': c.scheduled_time, 'actual': c.actual_arrival_time, 'meta': meta,
            })
        pos = None
        if self.state == 'in_progress' and stops:
            pos = float(max(last_done, 0))
            if 0 <= last_done < len(stops) - 1:
                a = checks[last_done].actual_arrival_time or now
                nxt = checks[last_done + 1].scheduled_time
                if nxt:
                    nxt = nxt + timedelta(minutes=delay_now)
                    span = max(60.0, (nxt - a).total_seconds())
                    pos = last_done + min(0.95, max(0.0, (now - a).total_seconds() / span))
        return stops, pos, delay_now

    @api.depends('stop_check_ids', 'stop_check_ids.status', 'stop_check_ids.actual_arrival_time', 'state', 'trip_direction')
    def _compute_stop_line_html(self):
        for trip in self:
            if not trip.id or not trip.stop_check_ids:
                trip.stop_line_html = False
                continue
            stops, pos, _delay = trip._ui_stops_and_progress()
            trip.stop_line_html = stop_line_html(stops, pos)

    # ---- mapa incrustado: pagina propia que lee el historial guardado en Odoo
    def _bridge_live_url(self):
        """URL del visor en vivo (micro-sistema Traccar) en pantalla completa."""
        self.ensure_one()
        icp = self.env['ir.config_parameter'].sudo()
        base = (icp.get_param('fleet_traccar.map_url') or 'http://localhost:3050').strip().rstrip('/')
        params = {}
        user = (icp.get_param('fleet_traccar.user') or '').strip()
        password = icp.get_param('fleet_traccar.password') or ''
        if user:
            params['user'] = user
        if password:
            params['pass'] = password
        if self.vehicle_id.traccar_device_id:
            params['deviceId'] = str(self.vehicle_id.traccar_device_id)
        elif self.vehicle_id.gps_imei:
            params['imei'] = str(self.vehicle_id.gps_imei)
        if self.state in ('in_progress', 'completed'):
            params['autoRoute'] = 'true'
        return '%s/?%s' % (base, urllib.parse.urlencode(params))

    @api.depends('route_id', 'vehicle_id', 'vehicle_id.traccar_device_id', 'vehicle_id.gps_imei',
                 'stop_check_ids', 'stop_check_ids.status', 'point_ids', 'incident_ids')
    def _compute_trip_map_html(self):
        for trip in self:
            if not trip.id:
                trip.trip_map_html = ('<div class="alert alert-info py-2 px-3 small">'
                                      'Guarde el recorrido para ver su mapa.</div>')
                continue
            trip.trip_map_html = map_frame_html(
                'Trazado programado y recorrido real', '/transport/trip/%d/map' % trip.id,
                live_url=trip._bridge_live_url(), live_label='Abrir visor en vivo (Traccar)')


class TransportTripStopCheckUI(models.Model):
    _inherit = 'transport.trip.stop.check'

    sched_label = fields.Char(string='Prevista', compute='_compute_ui_labels')
    arrival_label = fields.Char(string='Llegada', compute='_compute_ui_labels')

    @api.depends('scheduled_time', 'actual_arrival_time')
    def _compute_ui_labels(self):
        for chk in self:
            chk.sched_label = _hm(chk, chk.scheduled_time) or False
            chk.arrival_label = _hm(chk, chk.actual_arrival_time) or False


class TransportRouteUI(models.Model):
    _inherit = 'transport.route'

    route_line_html = fields.Html(string='Paradas y buses en la ruta', compute='_compute_route_line_html', sanitize=False)

    @api.depends('stop_ids', 'stop_ids.name', 'stop_ids.expected_offset_minutes', 'trip_ids', 'trip_ids.state')
    def _compute_route_line_html(self):
        for route in self:
            if not route.id or not route.stop_ids:
                route.route_line_html = False
                continue
            stops = route.stop_ids.sorted('sequence')
            plan = stop_line_html([{
                'name': clean_stop_name(s.name), 'status': 'pending',
                'meta': ('+%d min' % s.expected_offset_minutes) if s.expected_offset_minutes else 'salida',
            } for s in stops])
            html = ['<div class="ut-card" style="padding:14px 16px"><div class="ut-stat__label" style="margin-bottom:4px">Paradas programadas</div>%s</div>' % plan]
            for trip in route.trip_ids.filtered(lambda t: t.state == 'in_progress'):
                data, pos, delay = trip._ui_stops_and_progress()
                head = '%s · %s · %s' % (trip.vehicle_id.license_plate or trip.vehicle_id.name,
                                          'Regreso' if trip.trip_direction == 'inbound' else 'Ida',
                                          ('+%s min' % ('%.1f' % delay).rstrip('0').rstrip('.')) if delay > 0 else 'a tiempo')
                html.append('<div class="ut-card" style="padding:14px 16px;margin-top:10px">'
                            '<div class="ut-stat__label" style="margin-bottom:4px">En curso ahora: %s</div>%s</div>'
                            % (head, stop_line_html(data, pos)))
            route.route_line_html = ''.join(html)

    @api.depends('stop_ids', 'name', 'reference_coordinates', 'return_coordinates')
    def _compute_route_map_html(self):
        for route in self:
            if not route.id:
                route.route_map_html = ('<div class="alert alert-info py-2 px-3 small">'
                                        'Guarde la ruta para activar el diseñador de trazado y paradas.</div>')
                continue
            editor = '/transport/route/map_editor/%d' % route.id
            route.route_map_html = map_frame_html('Diseñador de trazado y paradas', editor,
                                                  live_url=editor, live_label='Abrir en pantalla completa', tall=True)


class FleetVehicleUI(models.Model):
    _inherit = 'fleet.vehicle'

    @api.depends('traccar_map_url', 'last_latitude', 'last_longitude')
    def _compute_traccar_map_iframe(self):
        for vehicle in self:
            if not vehicle.id:
                vehicle.traccar_map_iframe = ('<div class="alert alert-info py-2 px-3 small">'
                                              'Guarde el vehículo para ver su mapa.</div>')
                continue
            live = without_compact(vehicle.traccar_map_url)
            vehicle.traccar_map_iframe = map_frame_html(
                'Última posición y recorrido reciente', '/transport/vehicle/%d/map' % vehicle.id,
                live_url=live or None, live_label='Abrir visor en vivo (Traccar)')
