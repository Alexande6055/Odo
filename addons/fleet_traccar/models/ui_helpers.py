# -*- coding: utf-8 -*-
"""Piezas de interfaz generadas en servidor (HTML estatico, sin scripts).

La linea de paradas "tipo metro" se dibuja con las clases .ut-line / .ut-st de
static/src/scss/ut_theme.scss, las mismas que usa el panel de inicio.
"""
import urllib.parse
from html import escape

STATUS_CLASS = {'visited': 'visited', 'delayed': 'delayed', 'missed': 'missed'}


def local_dt(record, dt):
    """Fecha/hora UTC de la base -> hora local aware (zona del usuario o America/Guayaquil)."""
    import pytz
    from odoo import fields
    tz_name = record.env.context.get('tz') or record.env.user.tz or 'America/Guayaquil'
    try:
        tz = pytz.timezone(tz_name)
    except Exception:
        tz = pytz.timezone('America/Guayaquil')
    return pytz.utc.localize(fields.Datetime.to_datetime(dt)).astimezone(tz)


def stop_line_html(stops, pos=None):
    """Linea de paradas.

    :param stops: lista (en orden de recorrido) de dicts con name, status y meta.
    :param pos: posicion del bus entre paradas (0 = primera parada); None = sin bus.
    """
    if not stops:
        return ''
    n = len(stops)
    nxt = next((i for i, s in enumerate(stops) if s['status'] == 'pending'), None)
    items = []
    for i, s in enumerate(stops):
        cls = 'ut-st--' + STATUS_CLASS.get(s['status'], 'pending')
        if i == nxt:
            cls += ' ut-st--next'
        items.append(
            '<li class="ut-st %s"><span class="ut-st__dot"></span>'
            '<span class="ut-st__name">%s</span><span class="ut-st__meta">%s</span></li>'
            % (cls, escape(s['name']), escape(s.get('meta') or ''))
        )
    bus = ''
    style = '--n:%d' % n
    extra = ''
    if pos is not None:
        style += ';--pos:%s' % round(pos, 3)
        extra = ' ut-line--has-bus'
        bus = '<span class="ut-line__bus"><i class="fa fa-bus" title="Bus"></i></span>'
    return ('<div class="ut-line%s" style="%s"><div class="ut-line__scroll"><div class="ut-line__inner">%s'
            '<ol class="ut-line__track">%s</ol></div></div></div>') % (extra, style, bus, ''.join(items))


def clean_stop_name(name):
    """Quita la numeracion inicial ("2. Parada X" -> "Parada X")."""
    name = (name or '').strip()
    head, sep, tail = name.partition('. ')
    return tail if sep and head.isdigit() else name


def map_frame_html(title, src, live_url=None, live_label=None, tall=False):
    """Marco de mapa incrustado (iframe) con barra de titulo y enlace a pantalla completa."""
    link = ''
    if live_url:
        link = '<a href="%s" target="_blank" rel="noopener">%s <i class="fa fa-external-link"></i></a>' % (
            escape(live_url, quote=True), escape(live_label or 'Abrir'))
    return (
        '<div class="ut-mapframe%s"><div class="ut-mapframe__bar"><span>%s</span>%s</div>'
        '<iframe src="%s" title="%s" loading="lazy" allow="geolocation"></iframe></div>'
        % (' ut-mapframe--tall' if tall else '', escape(title), link, escape(src, quote=True), escape(title, quote=True))
    )


def without_compact(url):
    """Quita el parametro compact (modo incrustado) de una URL del visor en vivo."""
    if not url:
        return url
    parts = urllib.parse.urlsplit(url)
    query = [kv for kv in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if kv[0] != 'compact']
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(query)))
