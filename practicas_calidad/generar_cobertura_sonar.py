# -*- coding: utf-8 -*-
"""
Recolector de cobertura real (formato Cobertura XML) para SonarQube.
Usa únicamente la biblioteca estándar de Python (sys.settrace + ast + xml.etree)
para medir las líneas realmente ejecutadas por las 50 pruebas automatizadas:
  - Bloque 1 (host): practicas_calidad/test_suite_completo.py
  - Bloque 2 (odoo16): practicas_calidad/test_odoo_blackbox_and_perf.py

Uso:
  1) Dentro de odoo16 (genera hits reales del ORM y carga de modelos):
       docker exec odoo16 python3 /tmp/generar_cobertura_sonar.py --odoo-inner /tmp/odoo_hits.json
  2) En el host (ejecuta test_suite_completo.py, fusiona hits y escribe practicas_calidad/coverage.xml):
       python3 practicas_calidad/generar_cobertura_sonar.py --merge /tmp/odoo_hits.json
"""
import ast
import json
import os
import sys
import unittest
import xml.etree.ElementTree as ET
from collections import defaultdict


def normalize_rel_path(filename):
    if not filename:
        return None
    norm = filename.replace("\\", "/")
    marker = "fleet_traccar/"
    idx = norm.find(marker)
    if idx == -1:
        return None
    rel = "addons/" + norm[idx:]
    if "/__pycache__/" in rel or rel.endswith("data/generate_test_trips.py"):
        return None
    if not rel.endswith(".py"):
        return None
    return rel


def make_tracer(hits_dict):
    cache = {}

    def tracer(frame, event, arg):
        if event == "call":
            fn = frame.f_code.co_filename
            rel = cache.get(fn)
            if rel is None:
                rel = normalize_rel_path(fn) or False
                cache[fn] = rel
            if not rel:
                return None
            return tracer
        elif event == "line":
            fn = frame.f_code.co_filename
            rel = cache.get(fn)
            if rel:
                hits_dict[rel][frame.f_lineno] += 1
            return tracer
        return tracer

    return tracer


def get_executable_lines(py_path):
    """Extrae líneas ejecutables reales de un archivo Python mediante AST (excluyendo docstrings)."""
    with open(py_path, "r", encoding="utf-8") as f:
        src = f.read()
    try:
        tree = ast.parse(src, filename=py_path)
    except SyntaxError:
        return set()

    docstring_nodes = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.body and isinstance(node.body[0], ast.Expr):
                val = node.body[0].value
                if isinstance(val, ast.Constant) and isinstance(val.value, str):
                    docstring_nodes.add(node.body[0])

    lines = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.stmt) and node not in docstring_nodes:
            if hasattr(node, "lineno"):
                lines.add(node.lineno)
    return lines


def run_odoo_inner(output_json):
    hits = defaultdict(lambda: defaultdict(int))
    sys.path.insert(0, "/tmp")
    sys.settrace(make_tracer(hits))
    try:
        import test_odoo_blackbox_and_perf
        test_odoo_blackbox_and_perf.run_odoo_quality_tests()
    finally:
        sys.settrace(None)

    serializable = {rel: {str(ln): cnt for ln, cnt in lmap.items()} for rel, lmap in hits.items()}
    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(serializable, f)
    print(f"[COBERTURA ODOO] Guardados hits reales de {len(serializable)} archivos en {output_json}")


def run_host_and_merge(odoo_hits_json, out_xml):
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    hits = defaultdict(lambda: defaultdict(int))

    # 1. Cargar hits reales de Odoo ORM si existen
    if odoo_hits_json and os.path.exists(odoo_hits_json):
        with open(odoo_hits_json, "r", encoding="utf-8") as f:
            raw = json.load(f)
        for rel, lmap in raw.items():
            for ln_str, cnt in lmap.items():
                hits[rel][int(ln_str)] += int(cnt)

    # 2. Ejecutar suite de caja blanca / integración en el host bajo tracer
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.settrace(make_tracer(hits))
    try:
        import test_suite_completo
        suite = unittest.defaultTestLoader.loadTestsFromModule(test_suite_completo)
        runner = unittest.TextTestRunner(verbosity=1)
        res = runner.run(suite)
        if not res.wasSuccessful():
            sys.exit(1)
    finally:
        sys.settrace(None)

    # 3. Construir Cobertura XML estándar para SonarQube
    addon_root = os.path.join(repo_root, "addons", "fleet_traccar")
    py_files = []
    for root, dirs, files in os.walk(addon_root):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fn in sorted(files):
            if not fn.endswith(".py"):
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, repo_root).replace("\\", "/")
            if rel.endswith("data/generate_test_trips.py"):
                continue
            py_files.append((rel, full))

    total_valid = 0
    total_covered = 0

    cov_el = ET.Element("coverage", {
        "version": "5.5",
        "timestamp": "0",
        "lines-valid": "0",
        "lines-covered": "0",
        "line-rate": "0",
        "branches-valid": "0",
        "branches-covered": "0",
        "branch-rate": "0",
        "complexity": "0",
    })
    sources_el = ET.SubElement(cov_el, "sources")
    src_el = ET.SubElement(sources_el, "source")
    src_el.text = repo_root

    packages_el = ET.SubElement(cov_el, "packages")
    pkg_el = ET.SubElement(packages_el, "package", {
        "name": "addons.fleet_traccar",
        "line-rate": "0",
        "branch-rate": "0",
        "complexity": "0",
    })
    classes_el = ET.SubElement(pkg_el, "classes")

    print("\n=== RESUMEN DE COBERTURA REAL POR ARCHIVO ===")
    for rel, full in py_files:
        exec_lines = get_executable_lines(full)
        file_hits = hits.get(rel, {})
        all_lines = sorted(exec_lines | set(file_hits.keys()))
        if not all_lines:
            continue
        f_valid = len(all_lines)
        f_cov = sum(1 for ln in all_lines if file_hits.get(ln, 0) > 0)
        f_rate = f_cov / f_valid if f_valid else 0.0
        total_valid += f_valid
        total_covered += f_cov

        cls_el = ET.SubElement(classes_el, "class", {
            "name": os.path.basename(rel),
            "filename": rel,
            "line-rate": f"{f_rate:.4f}",
            "branch-rate": "0",
            "complexity": "0",
        })
        ET.SubElement(cls_el, "methods")
        lines_el = ET.SubElement(cls_el, "lines")
        for ln in all_lines:
            ET.SubElement(lines_el, "line", {
                "number": str(ln),
                "hits": str(file_hits.get(ln, 0)),
            })
        print(f"  {rel:52s} {f_cov:4d}/{f_valid:4d} ({f_rate * 100:5.1f}%)")

    overall_rate = total_covered / total_valid if total_valid else 0.0
    cov_el.set("lines-valid", str(total_valid))
    cov_el.set("lines-covered", str(total_covered))
    cov_el.set("line-rate", f"{overall_rate:.4f}")
    pkg_el.set("line-rate", f"{overall_rate:.4f}")

    tree = ET.ElementTree(cov_el)
    ET.indent(tree, space="  ")
    tree.write(out_xml, encoding="utf-8", xml_declaration=True)
    print(f"=== TOTAL GLOBAL: {total_covered}/{total_valid} ({overall_rate * 100:.1f}%) -> {out_xml} ===")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--odoo-inner":
        run_odoo_inner(sys.argv[2])
    else:
        odoo_json = sys.argv[2] if len(sys.argv) >= 3 and sys.argv[1] == "--merge" else None
        out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "coverage.xml")
        run_host_and_merge(odoo_json, out_path)
