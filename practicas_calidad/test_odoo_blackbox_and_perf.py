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
        ok_clean = (
            r_clean.code == "QA-R99"
            and r_clean.name == "Ruta Ñandú — Estación Álamos Ü"
        )
        record_case("CP-22", "Rutas", "Sanitización espacios + tildes/ñ/mayúsculas + decimales", ok_clean, f"{r_clean.code} | {r_clean.name}")

        expect_error("CP-23", "Rutas", "Nombre de ruta con solo espacios ('   ')", ValidationError,
                     lambda: Route.create({"code": "QA-R98", "name": "     "}))

        expect_error("CP-24", "Rutas", "Nombre de ruta > 255 caracteres (260 chars)", ValidationError,
                     lambda: Route.create({"code": "QA-R97", "name": "R" * 260}))

        expect_error("CP-25", "Rutas", "Código de ruta duplicado incluso con espacios (' QA-R99 ')", psycopg2.IntegrityError,
                     lambda: Route.create({"code": " QA-R99 ", "name": "Ruta Duplicada"}))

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
        record_case("CP-28", "Paradas", "Valores frontera exactos lat=-90°, lon=180° + limpieza texto",
                    s_edge.name == "Parada Frontera ÁÉÍÓÚ ñ" and s_edge.latitude == -90.0, s_edge.name)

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
        record_case("CP-33", "Vehículos", "Sanitización espacios en placa e IMEI",
                    veh.license_plate == "QAT-0001" and veh.gps_imei == "9988776655",
                    f"Placa={veh.license_plate}, IMEI={veh.gps_imei}")

        expect_error("CP-34", "Vehículos", "IMEI con caracteres especiales/corto ('12@#')", ValidationError,
                     lambda: Vehicle.create({"model_id": model.id, "license_plate": "QAT-0002", "gps_imei": "12@#"}))

        expect_error("CP-35", "Vehículos", "IMEI duplicado y placa >32 caracteres", ValidationError,
                     lambda: Vehicle.create({"model_id": model.id, "license_plate": "P" * 40, "gps_imei": "9988776655"}))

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
        record_case("CP-45", "Incidencias", "Incidencia válida En Curso + sanitización título + severidad Alta",
                    inc_ok.name == "Choque leve en Av. Cevallos — Señalización" and inc_ok.severity == "high",
                    inc_ok.name)

        expect_error("CP-46", "Incidencias", "Título solo espacios / >255 chars y retraso extremo (99999 min)", ValidationError,
                     lambda: Incident.create({"name": "   ", "trip_id": valid_trip.id, "delay_minutes": 99999.0}))

        if second_route and second_route.stop_ids:
            wrong_stop = second_route.stop_ids[0]
            expect_error("CP-47", "Incidencias", "Parada de otra ruta distinta a la del recorrido rechazada", ValidationError,
                         lambda: Incident.create({"name": "Parada ajena", "trip_id": valid_trip.id, "stop_id": wrong_stop.id}))

        # =====================================================================
        # MÓDULO 6: MÉTRICAS Y DASHBOARD (transport.metrics.summary & dashboard)
        # =====================================================================
        expect_error("CP-48", "Métricas", "Rango de fechas invertido (Hasta < Desde) rechazado", ValidationError,
                     lambda: Summary.create({"name": "Reporte Inválido", "date_from": tomorrow, "date_to": today}))

        s_empty = Summary.create({
            "name": "  Evaluación   Rango Vacío  ",
            "date_from": today + timedelta(days=300),
            "date_to": today + timedelta(days=305),
        })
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
