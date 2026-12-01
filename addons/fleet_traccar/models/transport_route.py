# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from .geo_utils import normalize_clean_text

class TransportRoute(models.Model):
    _name = 'transport.route'
    _description = 'Ruta de Transporte Universitario'
    _order = 'name asc'

    name = fields.Char(
        string='Nombre de la Ruta',
        required=True,
        help="Ej: Campus Huachi - Campus Ingahurco"
    )
    code = fields.Char(
        string='Código de Ruta',
        required=True,
        copy=False,
        help="Identificador único (ej: UTA-R01)"
    )
    origin = fields.Char(
        string='Punto de Origen (Ida)',
        default='Tomado automáticamente del 1er vértice de ida',
        help="Lugar de partida de ida. Se toma automáticamente del primer vértice trazado en el mapa."
    )
    destination = fields.Char(
        string='Punto de Destino (Llegada Ida)',
        default='Tomado automáticamente del último vértice de ida',
        help="Lugar de llegada de ida. Se toma automáticamente del último vértice trazado en el mapa."
    )
    origin_return = fields.Char(
        string='Origen del Retorno',
        default='Tomado automáticamente del 1er vértice de retorno',
        help="Lugar de partida del tramo de regreso."
    )
    destination_return = fields.Char(
        string='Destino del Retorno',
        default='Tomado automáticamente del último vértice de retorno',
        help="Lugar de llegada final del tramo de regreso."
    )
    outbound_distance = fields.Float(
        string='Distancia de Ida (km)',
        digits=(6, 2),
        default=0.0,
        help="Distancia calculada del tramo de ida en kilómetros."
    )
    return_distance = fields.Float(
        string='Distancia de Retorno (km)',
        digits=(6, 2),
        default=0.0,
        help="Distancia calculada del tramo de regreso en kilómetros."
    )
    estimated_distance = fields.Float(
        string='Distancia Total Ida + Retorno (km)',
        digits=(6, 2),
        compute='_compute_total_distance',
        store=True,
        help="Distancia total acumulada de ida y regreso."
    )
    estimated_duration = fields.Float(
        string='Duración Estimada Ida (min)',
        digits=(6, 1),
        default=25.0,
        help="Tiempo previsto de viaje para el tramo de ida en minutos. NOTA: Este tiempo ya debe comprender el tiempo total estimado de las paradas intermedias."
    )
    return_duration = fields.Float(
        string='Duración Estimada Retorno (min)',
        digits=(6, 1),
        default=25.0,
        help="Tiempo previsto de viaje para el tramo de regreso en minutos. NOTA: Este tiempo ya debe comprender el tiempo total estimado de las paradas intermedias."
    )
    layover_duration = fields.Float(
        string='Tiempo de Espera en Cabecera (min)',
        default=15.0,
        digits=(5, 1),
        help="Tiempo estimado de espera o regulación en el punto final antes de iniciar el tramo de regreso (opcional)."
    )
    allowed_deviation_meters = fields.Float(
        string='Tolerancia de Desvío (metros)',
        default=150.0,
        help="Distancia máxima permitida en metros fuera del corredor de la ruta antes de disparar una alarma de desviación."
    )
    description = fields.Text(
        string='Descripción / Notas'
    )
    active = fields.Boolean(
        string='Activo',
        default=True
    )
    color = fields.Integer(
        string='Color'
    )
    reference_coordinates = fields.Text(
        string='Coordenadas del Trazado de Ida',
        help="Pares de coordenadas lat,lon del tramo de ida (Línea Azul)."
    )
    return_coordinates = fields.Text(
        string='Coordenadas del Trazado de Regreso',
        help="Pares de coordenadas lat,lon del tramo de regreso (Línea Naranja)."
    )
    route_map_html = fields.Html(
        string='Mapa Interactivo de la Ruta',
        compute='_compute_route_map_html',
        sanitize=False
    )
    stop_ids = fields.One2many(
        'transport.route.stop',
        'route_id',
        string='Puntos de Control / Paradas'
    )
    stop_count = fields.Integer(
        string='Total Paradas',
        compute='_compute_counts'
    )
    trip_ids = fields.One2many(
        'transport.trip',
        'route_id',
        string='Recorridos Realizados'
    )
    trip_count = fields.Integer(
        string='Total Recorridos',
        compute='_compute_counts'
    )

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'El código de ruta debe ser único.')
    ]

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            for fname in ('name', 'code', 'origin', 'destination', 'origin_return', 'destination_return'):
                if fname in vals and isinstance(vals[fname], str):
                    vals[fname] = normalize_clean_text(vals[fname])
        return super(TransportRoute, self).create(vals_list)

    def write(self, vals):
        for fname in ('name', 'code', 'origin', 'destination', 'origin_return', 'destination_return'):
            if fname in vals and isinstance(vals[fname], str):
                vals[fname] = normalize_clean_text(vals[fname])
        return super(TransportRoute, self).write(vals)

    @api.constrains('name', 'code')
    def _check_route_texts(self):
        for route in self:
            if not route.name or not route.name.strip():
                raise ValidationError(_("El nombre de la ruta no puede estar vacío ni contener solo espacios."))
            if len(route.name) > 255:
                raise ValidationError(_("El nombre de la ruta no puede superar los 255 caracteres."))
            if not route.code or not route.code.strip():
                raise ValidationError(_("El código de la ruta no puede estar vacío ni contener solo espacios."))
            if len(route.code) > 32:
                raise ValidationError(_("El código de la ruta no puede superar los 32 caracteres."))

    @api.constrains('outbound_distance', 'return_distance', 'estimated_duration', 'return_duration', 'layover_duration', 'allowed_deviation_meters')
    def _check_route_numeric_values(self):
        for route in self:
            if (route.outbound_distance or 0.0) < 0 or (route.return_distance or 0.0) < 0:
                raise ValidationError(_("Las distancias de la ruta no pueden ser negativas."))
            if (route.outbound_distance or 0.0) > 500.0 or (route.return_distance or 0.0) > 500.0:
                raise ValidationError(_("Las distancias de la ruta no pueden superar los 500 km."))
            if (route.estimated_duration or 0.0) <= 0 or (route.return_duration or 0.0) <= 0:
                raise ValidationError(_("Las duraciones estimadas de ida y retorno deben ser mayores a 0 minutos."))
            if (route.estimated_duration or 0.0) > 1440.0 or (route.return_duration or 0.0) > 1440.0:
                raise ValidationError(_("Las duraciones estimadas no pueden superar los 1440 minutos (24 horas)."))
            if (route.layover_duration or 0.0) < 0 or (route.layover_duration or 0.0) > 1440.0:
                raise ValidationError(_("El tiempo de espera en cabecera debe estar entre 0 y 1440 minutos."))
            if (route.allowed_deviation_meters or 0.0) <= 0 or (route.allowed_deviation_meters or 0.0) > 50000.0:
                raise ValidationError(_("La tolerancia de desvío debe ser mayor a 0 y no superar los 50000 metros."))

    @api.depends('outbound_distance', 'return_distance')
    def _compute_total_distance(self):
        for route in self:
            route.estimated_distance = round((route.outbound_distance or 0.0) + (route.return_distance or 0.0), 2)

    def action_open_map_editor(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/transport/route/map_editor/{self.id}',
            'target': 'new',
        }

    def action_snap_route_to_streets(self):
        """
        Consulta OSRM (OpenStreetMap) usando las paradas ordenadas de la ruta
        para reemplazar trazados rectos por la geometría real de las calles (Ida y Regreso).
        """
        import json
        import requests
        from .geo_utils import calculate_total_path_distance

        for route in self:
            all_stops = route.stop_ids.sorted('sequence')
            if len(all_stops) < 2:
                continue

            out_stops = all_stops.filtered(lambda s: s.stop_direction in ('outbound', 'both')) or all_stops
            ret_stops = all_stops.filtered(lambda s: s.stop_direction in ('inbound', 'both'))
            if len(ret_stops) < 2:
                ret_stops = out_stops[::-1]

            def fetch_osrm(stops_seq):
                waypoints = ";".join(f"{s.longitude},{s.latitude}" for s in stops_seq)
                url = f"https://router.project-osrm.org/route/v1/driving/{waypoints}?overview=full&geometries=geojson"
                res = requests.get(url, timeout=15)
                if res.status_code == 200:
                    data = res.json()
                    if data.get('routes'):
                        coords = data['routes'][0]['geometry']['coordinates']
                        return [[round(c[1], 6), round(c[0], 6)] for c in coords]
                return None

            vals = {}
            out_coords = fetch_osrm(out_stops)
            if out_coords:
                vals['reference_coordinates'] = json.dumps(out_coords)
                vals['outbound_distance'] = round(calculate_total_path_distance(out_coords), 2)

            ret_coords = fetch_osrm(ret_stops)
            if ret_coords:
                vals['return_coordinates'] = json.dumps(ret_coords)
                vals['return_distance'] = round(calculate_total_path_distance(ret_coords), 2)

            if vals:
                route.write(vals)
        return True

    @api.depends('stop_ids', 'trip_ids')
    def _compute_counts(self):
        for route in self:
            route.stop_count = len(route.stop_ids)
            route.trip_count = len(route.trip_ids)

    def action_view_stops(self):
        self.ensure_one()
        return {
            'name': _('Puntos de Control / Paradas'),
            'type': 'ir.actions.act_window',
            'res_model': 'transport.route.stop',
            'view_mode': 'tree,form',
            'domain': [('route_id', '=', self.id)],
            'context': {'default_route_id': self.id},
        }


class TransportRouteStop(models.Model):
    _name = 'transport.route.stop'
    _description = 'Punto de Control / Parada de Ruta'
    _order = 'route_id, sequence, id'

    name = fields.Char(
        string='Nombre de la Parada',
        required=True,
        help="Ej: Parada Mall de los Andes"
    )
    sequence = fields.Integer(
        string='Orden / Secuencia',
        default=10
    )
    route_id = fields.Many2one(
        'transport.route',
        string='Ruta Perteneciente',
        required=True,
        ondelete='cascade'
    )
    latitude = fields.Float(
        string='Latitud GPS',
        digits=(10, 7),
        required=True
    )
    longitude = fields.Float(
        string='Longitud GPS',
        digits=(10, 7),
        required=True
    )
    expected_offset_minutes = fields.Integer(
        string='Tiempo Estimado de Llegada (+min)',
        default=0,
        help="Minutos estimados transcurridos desde la salida del viaje para llegar a este punto."
    )
    proximity_radius = fields.Float(
        string='Radio de Proximidad (m)',
        default=50.0,
        help="Radio en metros alrededor del punto para confirmar automáticamente que el bus pasó por la parada."
    )
    time_tolerance = fields.Integer(
        string='Tolerancia de Retraso (min)',
        default=5,
        help="Margen de minutos sobre el horario previsto antes de considerar la llegada como atraso."
    )
    is_mandatory = fields.Boolean(
        string='Parada Obligatoria',
        default=True
    )
    stop_direction = fields.Selection([
        ('outbound', 'Ida / Salida'),
        ('inbound', 'Retorno / Regreso'),
        ('both', 'Ambos Sentidos')
    ], string='Sentido Parada', default='outbound', required=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if 'name' in vals and isinstance(vals['name'], str):
                vals['name'] = normalize_clean_text(vals['name'])
        return super(TransportRouteStop, self).create(vals_list)

    def write(self, vals):
        if 'name' in vals and isinstance(vals['name'], str):
            vals['name'] = normalize_clean_text(vals['name'])
        return super(TransportRouteStop, self).write(vals)

    @api.constrains('name', 'latitude', 'longitude', 'proximity_radius', 'expected_offset_minutes', 'time_tolerance')
    def _check_stop_values(self):
        for stop in self:
            if not stop.name or not stop.name.strip():
                raise ValidationError(_("El nombre de la parada no puede estar vacío ni contener solo espacios."))
            if len(stop.name) > 255:
                raise ValidationError(_("El nombre de la parada no puede superar los 255 caracteres."))
            if stop.latitude < -90.0 or stop.latitude > 90.0:
                raise ValidationError(_("La latitud de la parada '%s' debe estar entre -90 y 90 grados.") % stop.name)
            if stop.longitude < -180.0 or stop.longitude > 180.0:
                raise ValidationError(_("La longitud de la parada '%s' debe estar entre -180 y 180 grados.") % stop.name)
            if (stop.proximity_radius or 0.0) <= 0 or (stop.proximity_radius or 0.0) > 5000.0:
                raise ValidationError(_("El radio de proximidad de la parada '%s' debe estar entre 1 y 5000 metros.") % stop.name)
            if (stop.expected_offset_minutes or 0) < 0 or (stop.expected_offset_minutes or 0) > 1440:
                raise ValidationError(_("El tiempo estimado de llegada (+min) debe estar entre 0 y 1440 minutos."))
            if (stop.time_tolerance or 0) < 0 or (stop.time_tolerance or 0) > 120:
                raise ValidationError(_("La tolerancia de retraso (min) debe estar entre 0 y 120 minutos."))

