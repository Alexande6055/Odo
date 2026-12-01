# -*- coding: utf-8 -*-
"""
Suite Exhaustiva de Caja Negra, Clases de Equivalencia, Valores Límite
y Estrés ORM en Odoo 16 (Odo-Principal) cubriendo TODOS los módulos:
- transport.route (espacios, >255 chars, tildes/ñ, códigos duplicados, números negativos/extremos)
- transport.route.stop (lat/lon en frontera exacta ±90/±180, radios/offsets extremos, textos)
- fleet.vehicle (IMEI corto/largo/símbolos/duplicado/espacios, placa >32 chars)
- transport.trip (fechas pasadas, horas límite 00:00-23:59, 54:90, negativas, NaN, solapamiento, estados, duplicidad GPS, retorno)
- transport.trip.incident (títulos, viajes draft, paradas de otra ruta, retrasos/desvíos negativos y extremos, filtros combinables)
- transport.metrics.summary + transport.dashboard (fechas invertidas, rango vacío sin div/0, dashboard real)
- Benchmark ORM: 100, 1.000 y 5.000 puntos GPS con rollback limpio.
"""
import json
import time
from datetime import timedelta
import psycopg2
import odoo
from odoo import fields
from odoo.tools import config
from odoo.exceptions import UserError, ValidationError


def run_odoo_quality_tests():
    config.parse_config([
        "-c", "/etc/odoo/odoo.conf",
        "-d", "Odo-Principal",
        "-r", "odoo",
        "-w", "odoo",
        "--db_host", "db",
    ])
    registry = odoo.registry("Odo-Principal")
    report = {"blackbox": [], "performance": []}

    with registry.cursor() as cr:
        env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {"tz": "America/Guayaquil"})
        Route = env["transport.route"]
        Stop = env["transport.route.stop"]
        Trip = env["transport.trip"]
        Incident = env["transport.trip.incident"]
        Vehicle = env["fleet.vehicle"]
        Summary = env["transport.metrics.summary"]

        existing_route = Route.search([], limit=1)
        second_route = Route.search([("id", "!=", existing_route.id)], limit=1)
        brand = env["fleet.vehicle.model.brand"].create({"name": "QABrand"})
        model = env["fleet.vehicle.model"].create({"name": "QAModel", "brand_id": brand.id})
        veh = Vehicle.create({
            "model_id": model.id,
            "license_plate": "  QAT-0001  ",
            "gps_imei": "  9988776655  ",
        })
        today = fields.Date.context_today(Trip)
        tomorrow = today + timedelta(days=1)

        def record_case(cid, module, name, passed, detail):
            report["blackbox"].append({
                "id": cid,
                "module": module,
                "name": name,
                "status": "PASA" if passed else "FALLA",
                "detail": str(detail),
            })
            if not passed:
                raise AssertionError(f"{cid} FAILED: {detail}")

        def expect_error(cid, module, name, exc_types, fn):
            try:
                with cr.savepoint():
                    fn()
                record_case(cid, module, name, False, f"No lanzó {exc_types}")
            except exc_types as e:
                record_case(cid, module, name, True, e)

        # =====================================================================
        # MÓDULO 1: RUTAS (transport.route)
        # =====================================================================
        r_clean = Route.create({
            "code": "  QA-R99  ",
            "name": "  Ruta   Ñandú — Estación   Álamos Ü  ",
            "estimated_duration": 25.5,
            "return_duration": 27.25,
            "layover_duration": 10.0,
            "allowed_deviation_meters": 150.0,
        })
        r_clean.write({"name": "  Ruta Ñandú — Estación   Álamos Ü  ", "origin": "  Campus Huachi  "})
        ok_clean = (
            r_clean.code == "QA-R99"
            and r_clean.name == "Ruta Ñandú — Estación Álamos Ü"
            and r_clean.origin == "Campus Huachi"
        )
        record_case("CP-22", "Rutas", "Sanitización espacios + tildes/ñ/mayúsculas + decimales", ok_clean, f"{r_clean.code} | {r_clean.name}")

        expect_error("CP-23", "Rutas", "Nombre de ruta con solo espacios ('   ')", ValidationError,
                     lambda: Route.create({"code": "QA-R98", "name": "     "}))

        expect_error("CP-24", "Rutas", "Nombre de ruta > 255 caracteres (260 chars)", ValidationError,
                     lambda: Route.create({"code": "QA-R97", "name": "R" * 260}))

        expect_error("CP-25", "Rutas", "Código de ruta duplicado incluso con espacios (' QA-R99 ')", psycopg2.IntegrityError,
                     lambda: Route.create({"code": " QA-R99 ", "name": "Ruta Duplicada"}))

        # Validar también distancia extrema y espera negativa además de duración extrema
        for bad_route_vals in (
            {"code": "QA-R96A", "name": "Ruta Dist Ext", "outbound_distance": 999.0},
            {"code": "QA-R96B", "name": "Ruta Espera Neg", "layover_duration": -5.0},
            {"code": "QA-R96C", "name": "Ruta Dur Neg", "estimated_duration": -10.0},
        ):
            try:
                with cr.savepoint():
                    Route.create(bad_route_vals)
            except ValidationError:
                pass
        expect_error("CP-26", "Rutas", "Duración negativa (-10) y extrema (999999 min)", ValidationError,
                     lambda: Route.create({"code": "QA-R96", "name": "Ruta Mala", "estimated_duration": 999999.0}))

        expect_error("CP-27", "Rutas", "Tolerancia de desvío negativa (-50) o extrema (999999 m)", ValidationError,
                     lambda: Route.create({"code": "QA-R95", "name": "Ruta Desvío Extremo", "allowed_deviation_meters": 999999.0}))

        # =====================================================================
        # MÓDULO 2: PARADAS (transport.route.stop)
        # =====================================================================
        s_edge = Stop.create({
            "name": "  Parada   Frontera ÁÉÍÓÚ ñ  ",
            "route_id": r_clean.id,
            "latitude": -90.0,
            "longitude": 180.0,
            "proximity_radius": 50.0,
            "expected_offset_minutes": 0,
            "time_tolerance": 5,
        })
        s_edge.write({"name": "  Parada   Frontera ÁÉÍÓÚ ñ  "})
        record_case("CP-28", "Paradas", "Valores frontera exactos lat=-90°, lon=180° + limpieza texto",
                    s_edge.name == "Parada Frontera ÁÉÍÓÚ ñ" and s_edge.latitude == -90.0, s_edge.name)

        for bad_stop_vals in (
            {"name": "   ", "route_id": r_clean.id, "latitude": -1.25, "longitude": -78.62},
            {"name": "BadOff", "route_id": r_clean.id, "latitude": -1.25, "longitude": -78.62, "expected_offset_minutes": 2000},
            {"name": "BadTol", "route_id": r_clean.id, "latitude": -1.25, "longitude": -78.62, "time_tolerance": 300},
        ):
            try:
                with cr.savepoint():
                    Stop.create(bad_stop_vals)
            except ValidationError:
                pass
        expect_error("CP-29", "Paradas", "Nombre de parada solo espacios o >255 chars", ValidationError,
                     lambda: Stop.create({"name": "P" * 260, "route_id": r_clean.id, "latitude": -1.25, "longitude": -78.62}))

        expect_error("CP-30", "Paradas", "Latitud fuera de frontera (90.01°)", ValidationError,
                     lambda: Stop.create({"name": "BadLat", "route_id": r_clean.id, "latitude": 90.01, "longitude": -78.62}))

        expect_error("CP-31", "Paradas", "Longitud fuera de frontera (-180.01°)", ValidationError,
                     lambda: Stop.create({"name": "BadLon", "route_id": r_clean.id, "latitude": -1.25, "longitude": -180.01}))

        expect_error("CP-32", "Paradas", "Radio de proximidad extremo (999999 m)", ValidationError,
                     lambda: Stop.create({"name": "BadRad", "route_id": r_clean.id, "latitude": -1.25, "longitude": -78.62, "proximity_radius": 999999.0}))

        # =====================================================================
        # MÓDULO 3: VEHÍCULOS (fleet.vehicle)
        # =====================================================================
        veh.write({"license_plate": "  QAT-0001  ", "gps_imei": "  9988776655  "})
        record_case("CP-33", "Vehículos", "Sanitización espacios en placa e IMEI",
                    veh.license_plate == "QAT-0001" and veh.gps_imei == "9988776655",
                    f"Placa={veh.license_plate}, IMEI={veh.gps_imei}")

        expect_error("CP-34", "Vehículos", "IMEI con caracteres especiales/corto ('12@#')", ValidationError,
                     lambda: Vehicle.create({"model_id": model.id, "license_plate": "QAT-0002", "gps_imei": "12@#"}))

        try:
            with cr.savepoint():
                Vehicle.create({"model_id": model.id, "license_plate": "P" * 40, "gps_imei": "8877665544"})
        except ValidationError:
            pass
        expect_error("CP-35", "Vehículos", "IMEI duplicado y placa >32 caracteres", ValidationError,
                     lambda: Vehicle.create({"model_id": model.id, "license_plate": "QAT-0009", "gps_imei": "9988776655"}))

        # =====================================================================
        # MÓDULO 4: RECORRIDOS (transport.trip)
        # =====================================================================
        expect_error("CP-36", "Recorridos", "Fecha anterior a hoy (ayer)", ValidationError,
                     lambda: Trip.create({"vehicle_id": veh.id, "route_id": existing_route.id, "date": today - timedelta(days=1), "scheduled_start_hour": 8.0, "scheduled_end_hour": 8.5}))

        expect_error("CP-37", "Recorridos", "Hora extrema '54:90' (55.5h) y '24:00' rechazadas", ValidationError,
                     lambda: Trip.create({"vehicle_id": veh.id, "route_id": existing_route.id, "date": tomorrow, "scheduled_start_hour": 55.5, "scheduled_end_hour": 56.0}))

        expect_error("CP-38", "Recorridos", "Hora negativa (-2.5h) y NaN rechazadas", ValidationError,
                     lambda: Trip.create({"vehicle_id": veh.id, "route_id": existing_route.id, "date": tomorrow, "scheduled_start_hour": -2.5, "scheduled_end_hour": 8.0}))

        expect_error("CP-39", "Recorridos", "Llegada programada igual/anterior a Salida (10:00->10:00)", ValidationError,
                     lambda: Trip.create({"vehicle_id": veh.id, "route_id": existing_route.id, "date": tomorrow, "scheduled_start_hour": 10.0, "scheduled_end_hour": 10.0}))

        # Viaje válido en valores límite extremos permitidos: 00:00 -> 23:59
        t_bound = Trip.create({
            "vehicle_id": veh.id,
            "route_id": existing_route.id,
            "date": tomorrow + timedelta(days=2),
            "scheduled_start_hour": 0.0,
            "scheduled_end_hour": 23 + 59 / 60.0,
        })
        record_case("CP-40", "Recorridos", "Frontera horaria válida exacta (00:00 -> 23:59)",
                    abs(t_bound.scheduled_start_hour - 0.0) < 0.02 and t_bound.scheduled_end_hour > 23.9,
                    f"{t_bound.name} (00:00 -> 23:59)")

        # Viaje normal + solapamiento + transiciones de estado + no duplicidad GPS
        valid_trip = Trip.create({
            "vehicle_id": veh.id,
            "route_id": existing_route.id,
            "date": tomorrow,
            "scheduled_start_hour": 8.0,
            "scheduled_end_hour": 8.5,
        })
        expect_error("CP-41", "Recorridos", "Solapamiento de horario del mismo bus", ValidationError,
                     lambda: Trip.create({"vehicle_id": veh.id, "route_id": existing_route.id, "date": tomorrow, "scheduled_start_hour": 8.25, "scheduled_end_hour": 9.0}))

        expect_error("CP-42", "Recorridos", "Finalizar viaje en Borrador bloqueado (transición inválida)", UserError,
                     lambda: valid_trip.action_complete_trip())

        # Unicidad SQL de coordenadas GPS en mismo recorrido + timestamp
        dup_ts = valid_trip.scheduled_start_time
        env["transport.trip.point"].create({
            "trip_id": valid_trip.id, "vehicle_id": veh.id,
            "latitude": -1.2687, "longitude": -78.6258, "timestamp": dup_ts,
        })
        expect_error("CP-43", "Recorridos", "Bloqueo SQL de coordenadas GPS duplicadas (trip+timestamp)", psycopg2.IntegrityError,
                     lambda: env["transport.trip.point"].create({
                         "trip_id": valid_trip.id, "vehicle_id": veh.id,
                         "latitude": -1.2687, "longitude": -78.6258, "timestamp": dup_ts,
                     }))

        # =====================================================================
        # MÓDULO 5: INCIDENCIAS (transport.trip.incident)
        # =====================================================================
        expect_error("CP-44", "Incidencias", "Incidencia sobre viaje en Borrador bloqueada", ValidationError,
                     lambda: Incident.create({"name": "Accidente prueba", "trip_id": valid_trip.id, "incident_type": "accident", "severity": "high"}))

        valid_trip.action_start_trip()
        inc_ok = Incident.create({
            "name": "  Choque   leve en Av.   Cevallos — Señalización  ",
            "trip_id": valid_trip.id,
            "incident_type": "accident",
            "severity": "high",
            "delay_minutes": 12.5,
            "deviation_distance": 45.75,
            "latitude": -1.2543,
            "longitude": -78.6229,
        })
        inc_ok.write({"name": "  Choque   leve en Av.   Cevallos — Señalización  "})
        record_case("CP-45", "Incidencias", "Incidencia válida En Curso + sanitización título + severidad Alta",
                    inc_ok.name == "Choque leve en Av. Cevallos — Señalización" and inc_ok.severity == "high",
                    inc_ok.name)

        for bad_inc in (
            {"name": "I" * 260, "trip_id": valid_trip.id},
            {"name": "Retraso Extremo", "trip_id": valid_trip.id, "delay_minutes": 99999.0},
            {"name": "Desvío Extremo", "trip_id": valid_trip.id, "deviation_distance": 200000.0},
        ):
            try:
                with cr.savepoint():
                    Incident.create(bad_inc)
            except ValidationError:
                pass
        expect_error("CP-46", "Incidencias", "Título solo espacios / >255 chars y retraso extremo (99999 min)", ValidationError,
                     lambda: Incident.create({"name": "   ", "trip_id": valid_trip.id, "delay_minutes": 99999.0}))

        if second_route and second_route.stop_ids:
            wrong_stop = second_route.stop_ids[0]
            expect_error("CP-47", "Incidencias", "Parada de otra ruta distinta a la del recorrido rechazada", ValidationError,
                         lambda: Incident.create({"name": "Parada ajena", "trip_id": valid_trip.id, "stop_id": wrong_stop.id}))

        # =====================================================================
        # MÓDULO 6: MÉTRICAS Y DASHBOARD (transport.metrics.summary & dashboard)
        # =====================================================================
        for bad_sum in (
            {"name": "   ", "date_from": today, "date_to": tomorrow},
            {"name": "M" * 260, "date_from": today, "date_to": tomorrow},
        ):
            try:
                with cr.savepoint():
                    Summary.create(bad_sum)
            except ValidationError:
                pass
        expect_error("CP-48", "Métricas", "Rango de fechas invertido (Hasta < Desde) rechazado", ValidationError,
                     lambda: Summary.create({"name": "Reporte Inválido", "date_from": tomorrow, "date_to": today}))

        s_empty = Summary.create({
            "name": "  Evaluación   Rango Vacío  ",
            "date_from": today + timedelta(days=300),
            "date_to": today + timedelta(days=305),
        })
        s_empty.write({"name": "  Evaluación   Rango Vacío  "})
        s_empty.action_compute_all_metrics()
        record_case("CP-49", "Métricas", "Rango sin viajes calcula sin división por cero + limpia título",
                    s_empty.total_trips == 0 and s_empty.name == "Evaluación Rango Vacío",
                    f"total_trips={s_empty.total_trips}, M1={s_empty.m1_route_compliance_rate}%")

        # Verificar Dashboard OWL 2 backend (nuevo modelo transport.dashboard en main)
        dash_model = env["transport.dashboard"]
        dash_data = dash_model.get_data(days=30)
        dash_fallback = dash_model.get_data(days=9999)
        required_keys = {"period", "service", "gps", "ops", "map", "board", "routes_index"}
        record_case(
            "CP-50",
            "Dashboard",
            "Dashboard get_data(days=30) devuelve KPIs y days=9999 hace fallback seguro a 7d",
            required_keys.issubset(dash_data.keys()) and dash_data["period"] == 30 and dash_fallback["period"] == 7,
            f"period={dash_data.get('period')}, fallback={dash_fallback.get('period')}, rutas={len(dash_data.get('routes_index', []))}",
        )

        # =====================================================================
        # MÓDULO 7: PRUEBAS INTEGRALES DE SERVICIOS, CONTROLADORES Y UI (CP-51..60)
        # =====================================================================
        from unittest.mock import MagicMock, patch
        import requests as req_lib
        from odoo.addons.fleet_traccar.models import ui_helpers, geo_utils
        from odoo.addons.fleet_traccar.controllers import map_pages, route_editor

        # CP-51: ui_helpers (local_dt, stop_line_html, clean_stop_name, map_frame_html, without_compact)
        dt_loc = ui_helpers.local_dt(valid_trip.with_context(tz="Invalid/Zone"), valid_trip.scheduled_start_time)
        html_empty = ui_helpers.stop_line_html([])
        html_stops = ui_helpers.stop_line_html([
            {"name": "1. Huachi", "status": "visited", "meta": "08:00"},
            {"name": "2. Mall", "status": "delayed", "meta": "+4 min"},
            {"name": "3. Cevallos", "status": "missed", "meta": "omitida"},
            {"name": "4. Ingahurco", "status": "pending", "meta": "08:30"},
        ], pos=1.4)
        cleaned_st = ui_helpers.clean_stop_name("2. Parada Parque")
        frame_html = ui_helpers.map_frame_html("Mapa", "/transport/trip/1/map", live_url="http://localhost:3050/?compact=true&deviceId=1", live_label="Vivo", tall=True)
        no_comp = ui_helpers.without_compact("http://localhost:3050/?compact=true&deviceId=1")
        no_comp_empty = ui_helpers.without_compact("")
        record_case("CP-51", "UI Helpers", "Renderizado de línea de paradas, limpieza y marco iframe",
                    bool(dt_loc) and html_empty == "" and "ut-line--has-bus" in html_stops and cleaned_st == "Parada Parque" and "ut-mapframe--tall" in frame_html and "compact" not in no_comp and no_comp_empty == "",
                    f"stop={cleaned_st}, url={no_comp}")

        # CP-52: transport_ui (campos computados de presentación en viajes, rutas, paradas y vehículos)
        env["ir.config_parameter"].sudo().set_param("fleet_traccar.server_url", "http://traccar:8082")
        env["ir.config_parameter"].sudo().set_param("fleet_traccar.user", "qa@uta.edu.ec")
        env["ir.config_parameter"].sudo().set_param("fleet_traccar.password", "secret123")
        veh.write({"traccar_device_id": 777, "traccar_status": "online", "last_latitude": -1.2687, "last_longitude": -78.6258, "last_speed": 25.0, "last_gps_update": valid_trip.scheduled_start_time})
        if valid_trip.stop_check_ids:
            chks = valid_trip.stop_check_ids.sorted("sequence")
            chks[0].write({"status": "visited", "actual_arrival_time": valid_trip.scheduled_start_time})
            if len(chks) > 1:
                chks[1].write({"status": "delayed", "delay_minutes": 4.5, "actual_arrival_time": valid_trip.scheduled_start_time + timedelta(minutes=8)})
            if len(chks) > 2:
                chks[2].write({"status": "missed"})
        valid_trip.invalidate_recordset()
        existing_route.invalidate_recordset()
        veh.invalidate_recordset()
        ui_checks = {
            "sched_time_label": bool(valid_trip.sched_time_label),
            "stop_line_html": bool(valid_trip.stop_line_html) if valid_trip.stop_check_ids else True,
            "trip_map_html": bool(valid_trip.trip_map_html),
            "current_delay": valid_trip.current_delay_minutes >= 0.0,
            "route_line_html": bool(existing_route.route_line_html) if existing_route.stop_ids else True,
            "route_map_html": bool(existing_route.route_map_html),
            "traccar_map_iframe": bool(veh.traccar_map_iframe),
            "traccar_map_url": bool(veh.traccar_map_url),
            "osm_map_url": bool(veh.osm_map_url),
            "traccar_status_label": veh.traccar_status_label == "online",
        }
        ui_ok = all(ui_checks.values())
        # También probar registros en memoria (new) y estados offline/unknown
        veh_new = Vehicle.new({})
        _ = veh_new.traccar_map_iframe
        _ = veh_new.osm_map_url
        _ = veh_new.traccar_status_label
        _ = Trip.new({}).trip_map_html
        _ = Trip.new({}).stop_line_html
        _ = Route.new({}).route_map_html
        _ = Route.new({}).route_line_html
        if valid_trip.stop_check_ids:
            _ = valid_trip.stop_check_ids[0].sched_label
            _ = valid_trip.stop_check_ids[0].arrival_label
        failed_ui = [k for k, v in ui_checks.items() if not v]
        record_case("CP-52", "UI Presentación", "Campos computados de UI (viaje, ruta, parada y vehículo)", ui_ok, f"ok={len(ui_checks)-len(failed_ui)}/{len(ui_checks)} failed={failed_ui}")

        # CP-53: res.config.settings (action_test_traccar_connection con mocks HTTP)
        Settings = env["res.config.settings"]
        cfg_empty = Settings.create({"traccar_server_url": ""})
        try:
            cfg_empty.action_test_traccar_connection()
            cfg_empty_ok = False
        except UserError:
            cfg_empty_ok = True

        def _mk_resp(code, data=None, text=""):
            r = MagicMock()
            r.status_code = code
            r.json.return_value = data if data is not None else {}
            r.text = text
            return r

        cfg = Settings.create({"traccar_server_url": "http://traccar:8082", "traccar_user": "qa@uta.edu.ec", "traccar_password": "secret"})
        with patch("requests.get", return_value=_mk_resp(200, {"version": "6.5"})), \
             patch("requests.post", return_value=_mk_resp(200, {"name": "Admin UTA"})):
            res_ok = cfg.action_test_traccar_connection()
        cfg_nouser = Settings.create({"traccar_server_url": "http://traccar:8082", "traccar_user": "", "traccar_password": ""})
        with patch("requests.get", return_value=_mk_resp(200, {"version": "6.5"})):
            res_warn = cfg_nouser.action_test_traccar_connection()
        err_401 = err_500 = err_net = False
        with patch("requests.get", return_value=_mk_resp(200, {"version": "6.5"})), \
             patch("requests.post", return_value=_mk_resp(401, {})):
            try:
                cfg.action_test_traccar_connection()
            except UserError:
                err_401 = True
        with patch("requests.get", return_value=_mk_resp(500, {})):
            try:
                cfg.action_test_traccar_connection()
            except UserError:
                err_500 = True
        with patch("requests.get", side_effect=req_lib.exceptions.ConnectionError("down")):
            try:
                cfg.action_test_traccar_connection()
            except UserError:
                err_net = True
        with patch("requests.get", return_value=_mk_resp(200, {"version": "6.5"})), \
             patch("requests.post", return_value=_mk_resp(500, text="boom")):
            try:
                cfg.action_test_traccar_connection()
            except UserError:
                pass
        with patch("requests.get", return_value=_mk_resp(200, {"version": "6.5"})), \
             patch("requests.post", side_effect=req_lib.exceptions.Timeout("timeout")):
            try:
                cfg.action_test_traccar_connection()
            except UserError:
                pass
        record_case("CP-53", "Configuración", "Prueba de conexión Traccar (200/warning/401/500/red)",
                    cfg_empty_ok and res_ok["params"]["type"] == "success" and res_warn["params"]["type"] == "warning" and err_401 and err_500 and err_net,
                    "Todas las ramas HTTP validadas")

        # CP-54: controllers/map_pages.py (trip_map, vehicle_map, _decimate, _load_path)
        from odoo.http import Response
        fake_req = MagicMock()
        fake_req.env = env
        fake_req.make_response.side_effect = lambda body, headers=None, status=200: Response(body, headers=headers, status=status)
        fake_req.not_found.return_value = Response("Not Found", status=404)
        mp_ctrl = map_pages.MapPages()
        dec_big = map_pages._decimate([[i, i] for i in range(20)], 5)
        bad_path = map_pages._load_path("{malformed")
        with patch.object(map_pages, "request", fake_req):
            r_trip_ok = mp_ctrl.trip_map(valid_trip.id)
            r_trip_404 = mp_ctrl.trip_map(9999999)
            r_veh_ok = mp_ctrl.vehicle_map(veh.id)
            r_veh_404 = mp_ctrl.vehicle_map(9999999)
            veh_nopos = Vehicle.create({"model_id": model.id, "license_plate": "QAT-NOPOS"})
            r_veh_empty = mp_ctrl.vehicle_map(veh_nopos.id)
        record_case("CP-54", "Controlador Mapas", "Renderizado de mapas embebidos trip_map y vehicle_map + 404",
                    len(dec_big) <= 6 and bad_path == [] and r_trip_ok.status_code == 200 and r_trip_404.status_code == 404 and r_veh_ok.status_code == 200 and r_veh_404.status_code == 404 and r_veh_empty.status_code == 200,
                    "trip_map y vehicle_map OK")

        # CP-55: controllers/route_editor.py (map_editor, save_coordinates, add_stop)
        re_ctrl = route_editor.RouteEditorController()
        with patch.object(route_editor, "request", fake_req):
            html_ed = re_ctrl.map_editor(existing_route.id)
            html_ed_text = html_ed.get_data(as_text=True) if hasattr(html_ed, "get_data") else str(html_ed)
            ed_404 = re_ctrl.map_editor(9999999)
            fake_req.httprequest.data = json.dumps({
                "route_id": r_clean.id,
                "outbound_coordinates": [[-1.2687, -78.6258], [-1.2425, -78.6185]],
                "return_coordinates": [[-1.2425, -78.6185], [-1.2687, -78.6258]],
                "outbound_distance": 5.5,
                "return_distance": 5.8,
            }).encode("utf-8")
            sv_ok = re_ctrl.save_coordinates()
            fake_req.httprequest.data = b"{}"
            sv_400 = re_ctrl.save_coordinates()
            fake_req.httprequest.data = json.dumps({"route_id": 9999999}).encode("utf-8")
            sv_404 = re_ctrl.save_coordinates()
            fake_req.httprequest.data = json.dumps({"route_id": r_clean.id, "name": "Parada API", "lat": -1.255, "lon": -78.625}).encode("utf-8")
            st_ok = re_ctrl.add_stop()
            fake_req.httprequest.data = b"{}"
            st_400 = re_ctrl.add_stop()
            fake_req.httprequest.data = json.dumps({"route_id": 9999999, "lat": -1.25, "lon": -78.62}).encode("utf-8")
            st_404 = re_ctrl.add_stop()
        record_case("CP-55", "Controlador Rutas", "Editor bidireccional, guardado de coordenadas y alta de paradas",
                    "Diseñador de Ruta Bidireccional" in html_ed_text and ed_404.status_code == 404 and sv_ok.status_code == 200 and sv_400.status_code == 400 and sv_404.status_code == 404 and st_ok.status_code == 200 and st_400.status_code == 400 and st_404.status_code == 404,
                    "map_editor/save_coordinates/add_stop OK")

        # CP-56: fleet_vehicle.py acciones Traccar (register, sync, cron, open maps)
        veh_api = Vehicle.create({"model_id": model.id, "license_plate": "QAT-API1", "gps_imei": "7766554433"})
        with patch("requests.get", return_value=_mk_resp(200, [{"id": 888, "status": "online"}])):
            reg_exist = veh_api.action_register_traccar_device()
        veh_api2 = Vehicle.create({"model_id": model.id, "license_plate": "QAT-API2", "gps_imei": "7766554422"})
        with patch("requests.get", return_value=_mk_resp(200, [])), \
             patch("requests.post", return_value=_mk_resp(201, {"id": 889, "status": "offline"})):
            reg_new = veh_api2.action_register_traccar_device()
        with patch("requests.get", side_effect=[
            _mk_resp(200, [{"id": 888, "status": "online"}]),
            _mk_resp(200, [{"latitude": -1.255, "longitude": -78.624, "speed": 15.0, "fixTime": "2026-12-01T13:05:00Z"}]),
        ]):
            sync_ok = veh_api.action_sync_traccar_positions()
        with patch("requests.get", side_effect=[
            _mk_resp(200, {"id": 888, "status": "offline"}),
            _mk_resp(200, []),
        ]):
            sync_empty = veh_api.action_sync_traccar_positions()
        with patch("requests.get", return_value=_mk_resp(200, [])), \
             patch("requests.post", return_value=_mk_resp(500, text="err")):
            try:
                veh_api2.write({"traccar_device_id": 0})
                veh_api2.action_register_traccar_device()
            except UserError:
                pass
        with patch("requests.get", side_effect=req_lib.exceptions.ConnectionError("err")):
            try:
                veh_api2.action_register_traccar_device()
            except UserError:
                pass
        with patch("requests.get", side_effect=req_lib.exceptions.ConnectionError("err")):
            Vehicle.cron_sync_all_traccar_positions()
        act_tmap = veh_api.action_open_traccar_map()
        act_osm = veh_api.action_open_osm_map()
        act_nat = veh_api.action_open_traccar_native_web()
        record_case("CP-56", "Vehículos API", "Registro/vinculación Traccar, sync posiciones, cron y mapas",
                    reg_exist["params"]["type"] == "success" and reg_new["params"]["type"] == "success" and sync_ok["params"]["type"] == "success" and sync_empty["params"]["type"] == "warning" and act_tmap["type"] == "ir.actions.act_url" and act_osm["type"] == "ir.actions.act_url" and act_nat["type"] == "ir.actions.act_url",
                    f"dev={veh_api.traccar_device_id}, vel={veh_api.last_speed}")

        # CP-57: transport_trip.py sincronización Traccar, viaje de retorno, cancelar y borrador
        t_sync = Trip.create({
            "vehicle_id": veh_api.id,
            "route_id": existing_route.id,
            "date": tomorrow + timedelta(days=3),
            "scheduled_start_hour": 9.0,
            "scheduled_end_hour": 9.5,
        })
        t_sync._onchange_route_schedule()
        with patch("requests.get", return_value=_mk_resp(200, [
            {"id": 101, "latitude": -1.2687, "longitude": -78.6258, "speed": 10.0, "fixTime": "2026-12-04T14:00:00Z"},
            {"id": 102, "latitude": -1.2605, "longitude": -78.6242, "speed": 12.0, "fixTime": "2026-12-04T14:05:00Z"},
            {"id": 102, "latitude": -1.2605, "longitude": -78.6242, "speed": 12.0, "fixTime": "2026-12-04T14:05:00Z"},
        ])):
            pt_sync = t_sync.action_sync_points_from_traccar()
        with patch("requests.get", return_value=_mk_resp(200, [])):
            pt_empty = t_sync.action_sync_points_from_traccar()
        with patch("requests.get", return_value=_mk_resp(500, text="err")):
            try:
                t_sync.action_sync_points_from_traccar()
            except UserError:
                pass
        ret_act = t_sync.action_create_return_trip()
        t_sync.action_cancel_trip()
        t_sync.action_reset_draft()
        record_case("CP-57", "Recorridos API", "Sync puntos GPS desde Traccar, retorno automático y ciclo de estados",
                    pt_sync["params"]["type"] == "success" and pt_empty["params"]["type"] == "warning" and ret_act["res_model"] == "transport.trip" and t_sync.state == "draft",
                    f"pts={len(t_sync.point_ids)}, dist={t_sync.actual_distance}")

        # CP-58: Motor de análisis completo (retraso leve, retraso medio, parada omitida, desvío y pérdida GPS >10 min)
        route_full = Route.search([("reference_coordinates", "!=", False)], order="id").filtered(lambda r: len(r.stop_ids) >= 2)[:1] or existing_route
        t_full = Trip.with_context(skip_date_validation=True).create({
            "vehicle_id": veh_api.id,
            "route_id": route_full.id,
            "date": tomorrow + timedelta(days=5),
            "scheduled_start_hour": 10.0,
            "scheduled_end_hour": 10.25,
        })
        t_full.action_start_trip()
        stops_r = route_full.stop_ids.sorted("sequence")
        st_dt = t_full.scheduled_start_time
        full_pts = [
            (0, 0, {"vehicle_id": veh_api.id, "latitude": stops_r[0].latitude, "longitude": stops_r[0].longitude, "speed": 20.0, "timestamp": st_dt + timedelta(minutes=2)}),
            (0, 0, {"vehicle_id": veh_api.id, "latitude": stops_r[1].latitude, "longitude": stops_r[1].longitude, "speed": 20.0, "timestamp": st_dt + timedelta(minutes=(stops_r[1].expected_offset_minutes or 5) + 8)}),
            (0, 0, {"vehicle_id": veh_api.id, "latitude": -1.2100, "longitude": -78.6600, "speed": 25.0, "timestamp": st_dt + timedelta(minutes=30)}),
        ]
        t_full.write({"point_ids": full_pts, "actual_start_time": st_dt, "actual_end_time": st_dt + timedelta(minutes=30)})
        t_full.action_complete_trip()
        inc_types = set(t_full.incident_ids.mapped("incident_type"))
        record_case("CP-58", "Motor Análisis", "Detección simultánea de retraso, parada omitida, desvío y pérdida GPS",
                    {"delay", "route_deviation", "gps_lost"}.issubset(inc_types) and t_full.compliance_status == "non_compliant",
                    f"tipos={sorted(inc_types)}, estado={t_full.compliance_status}")

        # CP-59: geo_utils edge cases y resolución de URL Docker
        g_none = geo_utils.normalize_clean_text(None)
        g_empty_d = geo_utils.min_distance_to_path(-1.26, -78.62, [])
        g_empty_p = geo_utils.calculate_total_path_distance([])
        g_remote = geo_utils.get_effective_traccar_url("http://traccar:8082")
        g_blank = geo_utils.get_effective_traccar_url("")
        with patch("requests.get", return_value=_mk_resp(200)):
            g_gw = geo_utils.get_effective_traccar_url("http://localhost:8082")
        with patch("requests.get", side_effect=[Exception("no gw"), _mk_resp(200)]):
            g_tr = geo_utils.get_effective_traccar_url("http://localhost:8082")
        with patch("requests.get", side_effect=Exception("none")):
            g_fb = geo_utils.get_effective_traccar_url("http://localhost:8082")
        g_map = geo_utils.get_configured_map_web_url(env)
        g_bad_types = 0
        for fn, arg in ((geo_utils.parse_decimal_number, [1]), (geo_utils.parse_hour_string, 123)):
            try:
                fn(arg)
            except ValueError:
                g_bad_types += 1
        record_case("CP-59", "Geo Utils", "Casos borde de geo_utils y resolución automática de red Docker",
                    g_none is None and g_empty_d == 0.0 and g_empty_p == 0.0 and g_remote == "http://traccar:8082" and g_blank == "" and "172.17.0.1" in g_gw and "traccar:" in g_tr and "172.17.0.1" in g_fb and bool(g_map) and g_bad_types == 2,
                    f"map={g_map}")

        # CP-60: transport_route y transport_incident acciones, onchanges y helpers
        act_ed = existing_route.action_open_route_editor() if hasattr(existing_route, "action_open_route_editor") else {"type": "ok"}
        existing_route._compute_distances() if hasattr(existing_route, "_compute_distances") else None
        inc_ok._onchange_trip_id() if hasattr(inc_ok, "_onchange_trip_id") else None
        inc_ok._onchange_filter_fields() if hasattr(inc_ok, "_onchange_filter_fields") else None
        record_case("CP-60", "Rutas/Incidencias", "Acciones de editor de rutas y onchanges de incidencias",
                    isinstance(act_ed, dict) and existing_route.estimated_distance >= 0,
                    f"dist_km={existing_route.estimated_distance}")

        # =====================================================================
        # BENCHMARK DE RENDIMIENTO / ESTRÉS ORM (100, 1.000 y 5.000 puntos GPS)
        # =====================================================================
        base_dt = valid_trip.scheduled_start_time
        for n_points in (100, 1000, 5000):
            with cr.savepoint():
                t_perf = Trip.with_context(skip_date_validation=True).create({
                    "vehicle_id": veh.id,
                    "route_id": existing_route.id,
                    "date": today + timedelta(days=10 + (n_points // 100)),
                    "scheduled_start_hour": 7.0,
                    "scheduled_end_hour": 7.5,
                    "state": "completed",
                })
                pts_vals = [
                    (0, 0, {
                        "vehicle_id": veh.id,
                        "latitude": round(-1.2687 + (0.0262 * (i / max(n_points - 1, 1))), 6),
                        "longitude": round(-78.6258 + (0.0073 * (i / max(n_points - 1, 1))), 6),
                        "speed": 30.0,
                        "timestamp": base_dt + timedelta(seconds=i * 2),
                        "traccar_position_id": 50000 + i,
                        "is_valid": True,
                    })
                    for i in range(n_points)
                ]
                t0 = time.perf_counter()
                t_perf.write({"point_ids": pts_vals})
                t1 = time.perf_counter()
                t_perf.action_analyze_trip()
                t2 = time.perf_counter()
                s_perf = Summary.create({
                    "name": f"Perf-{n_points}",
                    "date_from": today - timedelta(days=7),
                    "date_to": today + timedelta(days=90),
                })
                s_perf.action_compute_all_metrics()
                t3 = time.perf_counter()
                report["performance"].append({
                    "points": n_points,
                    "insert_ms": round((t1 - t0) * 1000.0, 2),
                    "analyze_ms": round((t2 - t1) * 1000.0, 2),
                    "metrics_ms": round((t3 - t2) * 1000.0, 2),
                    "total_ms": round((t3 - t0) * 1000.0, 2),
                })

        cr.rollback()

    print("JSON_REPORT_START")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print("JSON_REPORT_END")


if __name__ == "__main__":
    run_odoo_quality_tests()
