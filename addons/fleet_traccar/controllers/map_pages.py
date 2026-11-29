# -*- coding: utf-8 -*-
"""Paginas de mapa para incrustar en los formularios de Odoo (iframe, mismo origen).

Leen el historial guardado en Odoo (trazado programado, puntos GPS, paradas e
incidencias), por lo que funcionan sin depender de que Traccar este disponible.
Se ejecutan con los permisos del usuario (sin sudo).
"""
import json

from odoo import http
from odoo.http import request

from ..models.ui_helpers import clean_stop_name

PAGE = """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mapa</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
:root{--ink:#16202c;--text:#2b3644;--muted:#5b6776;--line:#e3e8ee;--primary:#1b4f9c;--ok:#1e9e5a;--warn:#e0a100;--bad:#d64545;--dev:#0e7490;--idle:#8a94a3}
html,body,#map{height:100%;margin:0}
body{font:13px/1.35 -apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;color:var(--text);background:#f6f8fa}
.tiles{filter:saturate(.3) brightness(1.06) contrast(.92)}
.panel{position:absolute;z-index:500;background:#fff;border:1px solid var(--line);border-radius:10px;box-shadow:0 1px 3px rgba(22,32,44,.15)}
.legend{left:10px;bottom:24px;padding:8px 10px;max-width:calc(100% - 20px);display:flex;gap:6px 12px;flex-wrap:wrap}
.legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px;vertical-align:-1px}
.legend .ln{display:inline-block;width:16px;height:0;border-top:3px solid var(--primary);margin-right:5px;vertical-align:3px}
.legend .ln.dash{border-top:3px dashed var(--idle)}
.toggles{right:10px;top:10px;padding:4px;display:flex;gap:2px}
.toggles button{border:0;background:transparent;border-radius:7px;padding:6px 10px;font:inherit;font-weight:600;color:var(--muted);cursor:pointer}
.toggles button[aria-pressed=true]{background:#e8f0fb;color:var(--primary)}
.toggles button:focus-visible{outline:2px solid var(--primary)}
.empty{left:50%;top:50%;transform:translate(-50%,-50%);padding:14px 18px;text-align:center;color:var(--muted)}
.st{width:26px;height:26px;border-radius:50%;background:#fff;border:3px solid var(--idle);color:var(--ink);display:flex;align-items:center;justify-content:center;font-weight:700;font-size:12px;box-shadow:0 1px 3px rgba(0,0,0,.3)}
.st.visited{border-color:var(--ok)}.st.delayed{border-color:var(--warn)}.st.missed{background:var(--bad);border-color:var(--bad);color:#fff}
.ev{width:24px;height:24px;border-radius:7px;color:#fff;display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 2px #fff,0 1px 4px rgba(0,0,0,.35)}
.ev svg{width:14px;height:14px;fill:none;stroke:#fff;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
.bus{width:30px;height:30px;border-radius:50%;background:var(--primary);display:flex;align-items:center;justify-content:center;box-shadow:0 0 0 3px #fff,0 2px 6px rgba(0,0,0,.35)}
.bus svg{width:16px;height:16px;fill:none;stroke:#fff;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.leaflet-tooltip{font:12px/1.35 inherit;color:var(--ink);border:1px solid var(--line);border-radius:8px;box-shadow:0 1px 4px rgba(22,32,44,.2)}
</style></head><body>
<div id="map"></div>
<div class="panel toggles" id="toggles" role="group" aria-label="Capas del mapa"></div>
<div class="panel legend" id="legend"></div>
<div class="panel empty" id="empty" hidden></div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const D = __DATA__;
const ICON = {
  delay:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  missed_stop:'<path d="M6 6l12 12M18 6L6 18"/>',
  route_deviation:'<path d="M5 7h9a4 4 0 010 8H8"/><path d="M11 12l-3 3 3 3"/>',
  incomplete_trip:'<circle cx="12" cy="12" r="9"/><path d="M5.6 18.4L18.4 5.6"/>',
  gps_lost:'<path d="M4 18h2M9 18v-4M14 18V10M19 18V6"/>',
  other:'<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16.5v.5"/>',
  bus:'<rect x="4" y="4" width="16" height="13" rx="2"/><path d="M4 11h16M8 21v-4M16 21v-4"/>'
};
const COLOR = {delay:'#e0a100',missed_stop:'#d64545',route_deviation:'#0e7490',incomplete_trip:'#d64545',gps_lost:'#8a94a3',other:'#8a94a3'};
const LABEL = {delay:'Retraso',missed_stop:'Parada omitida',route_deviation:'Desvío de ruta',incomplete_trip:'Recorrido incompleto',gps_lost:'Pérdida de señal GPS',other:'Otra incidencia'};
const svg = k => '<svg viewBox="0 0 24 24">'+ICON[k]+'</svg>';
const map = L.map('map',{zoomControl:true,scrollWheelZoom:false}).setView([-1.2549,-78.6267],13);
L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,className:'tiles',attribution:'© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(map);
const layers = {plan:L.layerGroup(),track:L.layerGroup(),events:L.layerGroup(),stops:L.layerGroup(),bus:L.layerGroup()};
const bounds = [];
const esc = s => String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
if (D.plan && D.plan.length) {
  L.polyline(D.plan,{color:'#8a94a3',weight:5,opacity:.85,dashArray:'2 9',lineCap:'round'}).addTo(layers.plan);
  bounds.push(...D.plan);
}
if (D.track && D.track.length > 1) {
  const pts = D.track.map(p=>[p[0],p[1]]);
  L.polyline(pts,{color:'#fff',weight:9,opacity:.95}).addTo(layers.track);
  L.polyline(pts,{color:'#1b4f9c',weight:5,opacity:.95}).bindTooltip('Recorrido real registrado').addTo(layers.track);
  L.circleMarker(pts[0],{radius:6,color:'#fff',weight:2,fillColor:'#16202c',fillOpacity:1}).bindTooltip('Inicio del registro').addTo(layers.track);
  if (!D.live) L.circleMarker(pts[pts.length-1],{radius:6,color:'#fff',weight:2,fillColor:'#16202c',fillOpacity:1}).bindTooltip('Fin del registro').addTo(layers.track);
  bounds.push(...pts);
}
(D.stops||[]).forEach(s=>{
  const m = L.marker([s.lat,s.lon],{icon:L.divIcon({className:'',html:'<div class="st '+s.status+'">'+esc(s.seq)+'</div>',iconSize:[26,26],iconAnchor:[13,13]})});
  const st = {visited:'A tiempo',delayed:'Con retraso',missed:'Omitida',pending:'Pendiente'}[s.status]||'';
  m.bindTooltip('<b>'+esc(s.name)+'</b><br>'+st+(s.meta?' · '+esc(s.meta):''),{direction:'top',offset:[0,-12]}).addTo(layers.stops);
  bounds.push([s.lat,s.lon]);
});
(D.events||[]).forEach(e=>{
  if(!e.lat && !e.lon) return;
  const m = L.marker([e.lat,e.lon],{icon:L.divIcon({className:'',html:'<div class="ev" style="background:'+COLOR[e.type]+'">'+svg(e.type)+'</div>',iconSize:[24,24],iconAnchor:[12,12]})});
  m.bindTooltip('<b>'+esc(LABEL[e.type]||e.type)+'</b><br>'+esc(e.name)+(e.time?'<br>'+esc(e.time):''),{direction:'top',offset:[0,-12]}).addTo(layers.events);
  bounds.push([e.lat,e.lon]);
});
if (D.bus) {
  L.marker([D.bus.lat,D.bus.lon],{icon:L.divIcon({className:'',html:'<div class="bus">'+svg('bus')+'</div>',iconSize:[30,30],iconAnchor:[15,15]}),zIndexOffset:1000})
   .bindTooltip(esc(D.bus.label),{direction:'top',offset:[0,-14]}).addTo(layers.bus);
  bounds.push([D.bus.lat,D.bus.lon]);
}
const defs = [['plan','Trazado programado'],['track','Recorrido real'],['stops','Paradas'],['events','Incidencias'],['bus','Bus']];
const tg = document.getElementById('toggles');
defs.forEach(([k,label])=>{
  const has = layers[k].getLayers().length; if(!has) return;
  layers[k].addTo(map);
  const b = document.createElement('button'); b.type='button'; b.textContent=label; b.setAttribute('aria-pressed','true');
  b.onclick = ()=>{ const on = b.getAttribute('aria-pressed')==='true'; on?map.removeLayer(layers[k]):layers[k].addTo(map); b.setAttribute('aria-pressed',on?'false':'true'); };
  tg.appendChild(b);
});
const lg = document.getElementById('legend'); const parts=[];
if (layers.plan.getLayers().length) parts.push('<span><span class="ln dash"></span>Trazado programado</span>');
if (layers.track.getLayers().length) parts.push('<span><span class="ln"></span>Recorrido real</span>');
if (layers.stops.getLayers().length) parts.push('<span><i style="background:#1e9e5a"></i>A tiempo</span><span><i style="background:#e0a100"></i>Retraso</span><span><i style="background:#d64545"></i>Omitida</span>');
const kinds = [...new Set((D.events||[]).map(e=>e.type))];
kinds.forEach(k=>parts.push('<span><i style="background:'+COLOR[k]+';border-radius:3px"></i>'+LABEL[k]+'</span>'));
if (parts.length) lg.innerHTML = parts.join(''); else lg.hidden = true;
if (bounds.length) map.fitBounds(bounds,{padding:[28,28],maxZoom:16});
if (D.empty) { const e=document.getElementById('empty'); e.textContent=D.empty; e.hidden=false; }
</script></body></html>
"""


def _render(data):
    payload = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    html = PAGE.replace('__DATA__', payload)
    return request.make_response(html, headers=[('Content-Type', 'text/html; charset=utf-8'),
                                                ('X-Content-Type-Options', 'nosniff')])


def _hm(record, dt):
    from odoo import fields
    return fields.Datetime.context_timestamp(record, dt).strftime('%d/%m %H:%M') if dt else ''


def _decimate(points, cap):
    """Reduce un trazado largo a ~`cap` puntos conservando el primero y el ultimo."""
    if len(points) <= cap:
        return points
    step = -(-len(points) // cap)
    out = points[::step]
    if out[-1] != points[-1]:
        out.append(points[-1])
    return out


def _load_path(raw):
    try:
        data = json.loads(raw or '[]')
    except ValueError:
        return []
    return [p for p in data if isinstance(p, (list, tuple)) and len(p) >= 2] if isinstance(data, list) else []


class MapPages(http.Controller):

    @http.route('/transport/trip/<int:trip_id>/map', type='http', auth='user', methods=['GET'])
    def trip_map(self, trip_id, **kwargs):
        trip = request.env['transport.trip'].browse(trip_id).exists()
        if not trip:
            return request.not_found()
        route = trip.route_id
        plan = _load_path(route.return_coordinates if trip.trip_direction == 'inbound' else route.reference_coordinates)
        checks = trip.stop_check_ids.sorted('sequence', reverse=(trip.trip_direction == 'inbound'))
        stops = [{
            'seq': i + 1, 'name': clean_stop_name(c.stop_id.name), 'lat': c.stop_id.latitude, 'lon': c.stop_id.longitude,
            'status': c.status, 'meta': (_hm(trip, c.actual_arrival_time) if c.actual_arrival_time else _hm(trip, c.scheduled_time)),
        } for i, c in enumerate(checks)]
        points = trip.point_ids.sorted('timestamp')
        track = [[p.latitude, p.longitude] for p in points]
        track = _decimate(track, 1500)
        events = [{
            'type': i.incident_type, 'name': i.name, 'lat': i.latitude, 'lon': i.longitude, 'time': _hm(trip, i.timestamp),
        } for i in trip.incident_ids]
        live = trip.state == 'in_progress'
        bus = None
        if live and trip.vehicle_id.last_latitude:
            v = trip.vehicle_id
            bus = {'lat': v.last_latitude, 'lon': v.last_longitude, 'label': '%s · %s km/h' % (v.license_plate or v.name, round(v.last_speed or 0))}
        empty = None
        if not plan and not track and not stops:
            empty = 'Este recorrido aún no tiene trazado ni posiciones GPS.'
        elif not track:
            empty = 'Todavía no hay posiciones GPS registradas para este recorrido.'
        return _render({'plan': plan, 'track': track, 'stops': stops, 'events': events, 'bus': bus, 'live': live, 'empty': empty})

    @http.route('/transport/vehicle/<int:vehicle_id>/map', type='http', auth='user', methods=['GET'])
    def vehicle_map(self, vehicle_id, **kwargs):
        vehicle = request.env['fleet.vehicle'].browse(vehicle_id).exists()
        if not vehicle:
            return request.not_found()
        trip = request.env['transport.trip'].search([('vehicle_id', '=', vehicle.id), ('state', 'in', ('in_progress', 'completed'))],
                                                    order='state desc, scheduled_start_time desc', limit=1)
        data = {'plan': [], 'track': [], 'stops': [], 'events': [], 'bus': None, 'live': bool(trip and trip.state == 'in_progress'), 'empty': None}
        if trip:
            route = trip.route_id
            data['plan'] = _load_path(route.return_coordinates if trip.trip_direction == 'inbound' else route.reference_coordinates)
            checks = trip.stop_check_ids.sorted('sequence', reverse=(trip.trip_direction == 'inbound'))
            data['stops'] = [{'seq': i + 1, 'name': clean_stop_name(c.stop_id.name), 'lat': c.stop_id.latitude,
                              'lon': c.stop_id.longitude, 'status': c.status, 'meta': ''} for i, c in enumerate(checks)]
            data['track'] = _decimate([[p.latitude, p.longitude] for p in trip.point_ids.sorted('timestamp')], 800)
        if vehicle.last_latitude or vehicle.last_longitude:
            data['bus'] = {'lat': vehicle.last_latitude, 'lon': vehicle.last_longitude,
                           'label': '%s · %s km/h · %s' % (vehicle.license_plate or vehicle.name, round(vehicle.last_speed or 0),
                                                         _hm(vehicle, vehicle.last_gps_update))}
        else:
            data['empty'] = 'Este vehículo aún no ha reportado su posición.'
        return _render(data)
