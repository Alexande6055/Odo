# Datos de demostración (simulados) — Ambato

Pobla la base de Odoo con rutas reales de Ambato, 5 buses, conductores, ~3 semanas de
recorridos con puntos GPS, incidencias detectadas por el motor del módulo y métricas.
Todo registro lleva la marca `[DATO SIMULADO]`. Es re-ejecutable (borra solo lo marcado).

```bash
docker cp scripts/seed_ambato/seed_ambato.py   odoo16:/tmp/seed_ambato.py
docker cp scripts/seed_ambato/ambato_routes.json odoo16:/tmp/ambato_routes.json
MSYS_NO_PATHCONV=1 docker exec odoo16 sh -c "echo \"exec(open('/tmp/seed_ambato.py', encoding='utf-8').read())\" \
  | odoo shell -d proyecto_transporte --db_host=db --db_user=odoo --db_password=odoo --no-http"
```

`ambato_routes.json` contiene los trazados por calle obtenidos de OSRM para las 3 rutas.
