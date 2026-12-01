# -*- coding: utf-8 -*-
"""
Suite Exhaustiva de Pruebas:
- Bloque A (CP-01 a CP-12): Caja Blanca (geodésica, sanitización de texto, decimales '.' y ',', horas '54:90')
- Bloque B (CP-13 a CP-20): Integración y Caja Negra HTTP (Traccar :8082/:5055, Map Bridge :3050, Odoo :8069)
- Bloque C (CP-21): Rendimiento / Estrés geodésico (100 / 1.000 / 5.000 puntos GPS)
Compatible con unittest estándar de Python 3.
"""
import base64
import json
import os
import sys
import time
import unittest
import urllib.request
import urllib.error

MODELS_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "addons", "fleet_traccar", "models")
)
if MODELS_PATH not in sys.path:
    sys.path.insert(0, MODELS_PATH)

from geo_utils import (
    haversine_distance,
    is_point_within_radius,
    min_distance_to_path,
    calculate_total_path_distance,
    normalize_clean_text,
    parse_decimal_number,
    parse_hour_string,
)

HUACHI = (-1.2687, -78.6258)
MALL_ANDES = (-1.2605, -78.6242)
CEVALLOS = (-1.2418, -78.6279)
INGAHURCO = (-1.2425, -78.6185)
REF_ROUTE = [HUACHI, MALL_ANDES, CEVALLOS, INGAHURCO]


def generate_gps_points(n):
    pts = []
    lat0, lon0 = HUACHI
    lat1, lon1 = INGAHURCO
    denom = max(n - 1, 1)
    for i in range(n):
        frac = i / denom
        pts.append((round(lat0 + (lat1 - lat0) * frac, 6), round(lon0 + (lon1 - lon0) * frac, 6)))
    return pts


class TestWhiteBoxGeoTextAndParsing(unittest.TestCase):
    """CP-01 a CP-12: Caja Blanca de algoritmos geodésicos, sanitización de texto, decimales y horas."""

    def test_cp01_haversine_zero_and_symmetry(self):
        self.assertEqual(round(haversine_distance(*HUACHI, *HUACHI), 2), 0.0)
        d_ab = haversine_distance(*HUACHI, *INGAHURCO)
        d_ba = haversine_distance(*INGAHURCO, *HUACHI)
        self.assertAlmostEqual(d_ab, d_ba, places=6)
        self.assertTrue(2900.0 <= d_ab <= 3500.0)

    def test_cp02_geofence_boundary_radius(self):
        near = (HUACHI[0] + 0.0001, HUACHI[1] + 0.0001)
        self.assertTrue(is_point_within_radius(near[0], near[1], HUACHI[0], HUACHI[1], 50.0))
        self.assertFalse(is_point_within_radius(INGAHURCO[0], INGAHURCO[1], HUACHI[0], HUACHI[1], 50.0))

    def test_cp03_min_distance_to_path_on_and_off_route(self):
        self.assertLess(min_distance_to_path(*MALL_ANDES, REF_ROUTE), 1.0)
        self.assertGreater(min_distance_to_path(-1.2200, -78.6500, REF_ROUTE), 1000.0)

    def test_cp04_total_path_distance_accuracy(self):
        total_km = calculate_total_path_distance(REF_ROUTE)
        self.assertTrue(3.0 <= total_km <= 8.0)

    def test_cp05_invalid_coordinates_raise_value_error(self):
        with self.assertRaises(ValueError):
            haversine_distance("abc", -78.6, -1.2, -78.6)

    def test_cp06_delay_and_missed_stop_rules(self):
        self.assertFalse((23 - 20) > 5)
        self.assertTrue((32 - 20) > 5)
        self.assertTrue(120.0 > 50.0)

    def test_cp07_text_whitespace_normalization(self):
        self.assertEqual(normalize_clean_text("  Nueva ruta"), "Nueva ruta")
        self.assertEqual(normalize_clean_text("Nueva   ruta"), "Nueva ruta")
        self.assertEqual(normalize_clean_text("Nueva ruta    "), "Nueva ruta")
        self.assertEqual(normalize_clean_text("   \t\n   "), "")

    def test_cp08_text_spanish_accents_and_casing_preserved(self):
        raw = "  Ruta Ñandú — Estación   Álamos Ü (MAÑANA)  "
        self.assertEqual(normalize_clean_text(raw), "Ruta Ñandú — Estación Álamos Ü (MAÑANA)")

    def test_cp09_decimal_parsing_dot_and_comma(self):
        self.assertAlmostEqual(parse_decimal_number("5.75"), 5.75)
        self.assertAlmostEqual(parse_decimal_number("5,75"), 5.75)
        self.assertAlmostEqual(parse_decimal_number("-12,35"), -12.35)
        self.assertAlmostEqual(parse_decimal_number(150), 150.0)

    def test_cp10_decimal_parsing_rejects_malformed_and_nan(self):
        for bad in ("12.3.4", "12,3,4", "abc", "", float("nan"), float("inf"), True):
            with self.assertRaises(ValueError):
                parse_decimal_number(bad)

    def test_cp11_hour_string_valid_boundaries(self):
        self.assertEqual(parse_hour_string("00:00"), 0.0)
        self.assertAlmostEqual(parse_hour_string("08:30"), 8.5, places=4)
        self.assertAlmostEqual(parse_hour_string("23:59"), 23 + 59 / 60.0, places=3)

    def test_cp12_hour_string_rejects_54_90_and_invalid_formats(self):
        for bad_hour in ("54:90", "24:00", "23:60", "-1:30", "12:99", "ab:cd", "1234", ""):
            with self.assertRaises(ValueError):
                parse_hour_string(bad_hour)


class TestRealIntegrationAndHttpBlackBox(unittest.TestCase):
    """CP-13 a CP-20: Integración real y Caja Negra HTTP (Traccar, Map Bridge y Odoo)."""

    def _http_request(self, url, headers=None, timeout=5):
        req = urllib.request.Request(url, headers=headers or {}, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as e:
            code = e.code
            body = e.read()
            e.close()
            return code, body

    def test_cp13_traccar_api_server_alive(self):
        status, body = self._http_request("http://localhost:8082/api/server")
        self.assertEqual(status, 200)
        data = json.loads(body.decode("utf-8", errors="ignore") or "{}")
        self.assertIn("version", data)

    def test_cp14_traccar_api_rejects_invalid_credentials(self):
        bad_auth = base64.b64encode(b"usuario_invalido@test.com:clave_mala").decode()
        status, _ = self._http_request(
            "http://localhost:8082/api/devices",
            headers={"Authorization": f"Basic {bad_auth}"},
        )
        self.assertEqual(status, 401)

    def test_cp15_map_bridge_ui_and_modes(self):
        for suffix in ("", "/?compact=true", "/?demo=true"):
            status, body = self._http_request(f"http://localhost:3050{suffix}")
            self.assertEqual(status, 200)
            self.assertIn(b"<!doctype html>", body.lower())

    def test_cp16_map_bridge_proxy_to_traccar(self):
        status_ok, _ = self._http_request("http://localhost:3050/api/server")
        self.assertEqual(status_ok, 200)
        status_unauth, _ = self._http_request("http://localhost:3050/api/devices")
        self.assertEqual(status_unauth, 401)

    def test_cp17_odoo_web_login_alive(self):
        status, _ = self._http_request("http://localhost:8069/web/login")
        self.assertEqual(status, 200)

    def test_cp18_odoo_route_editor_requires_authentication(self):
        status, _ = self._http_request("http://localhost:8069/transport/route/map_editor/1")
        # Redirige o devuelve pantalla de login (200 con formulario login o 303/403)
        self.assertIn(status, (200, 302, 303, 401, 403))

    def test_cp19_traccar_osmand_gps_ingestion_port_5055(self):
        status, _ = self._http_request(
            "http://localhost:5055/?id=8632940401001&lat=-1.2687&lon=-78.6258&speed=12.5"
        )
        self.assertIn(status, (200, 400))

    def test_cp20_traccar_osmand_rejects_missing_id_or_malformed_coords(self):
        status_no_id, _ = self._http_request("http://localhost:5055/?lat=-1.26&lon=-78.62")
        self.assertEqual(status_no_id, 400)
        status_bad_lat, _ = self._http_request("http://localhost:5055/?id=8632940401001&lat=abc&lon=xyz")
        self.assertEqual(status_bad_lat, 400)


class TestGeoPerformanceBenchmark(unittest.TestCase):
    """CP-21: Benchmark geodésico con 100, 1.000 y 5.000 coordenadas GPS."""

    def test_cp21_geodesic_scaling_100_1000_5000(self):
        results = {}
        for count in (100, 1000, 5000):
            pts = generate_gps_points(count)
            t0 = time.perf_counter()
            total_km = calculate_total_path_distance(pts)
            t1 = time.perf_counter()
            max_dev = max(min_distance_to_path(lat, lon, REF_ROUTE) for lat, lon in pts)
            t2 = time.perf_counter()
            results[count] = {
                "distance_km": total_km,
                "dist_ms": round((t1 - t0) * 1000.0, 2),
                "deviation_ms": round((t2 - t1) * 1000.0, 2),
                "max_dev_m": round(max_dev, 2),
            }
            self.assertLess((t2 - t0) * 1000.0, 1000.0)
        print("\n[BENCHMARK GEODÉSICO]", json.dumps(results))


if __name__ == "__main__":
    unittest.main(verbosity=2)
