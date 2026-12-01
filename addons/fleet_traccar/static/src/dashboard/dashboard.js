/** @odoo-module **/
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { loadCSS, loadJS } from "@web/core/assets";
import { deserializeDateTime } from "@web/core/l10n/dates";
import { Component, onMounted, onPatched, onWillUnmount, useExternalListener, useRef, useState } from "@odoo/owl";

const LEAFLET_CSS = "/fleet_traccar/static/lib/leaflet/leaflet.css";
const LEAFLET_JS = "/fleet_traccar/static/lib/leaflet/leaflet.js";
const CHART_JS = "/web/static/lib/Chart/Chart.js";
const CLUSTER_JS = "https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js";
const TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const REFRESH_MS = 30000;
const AMBATO = [-1.2549, -78.6267];
const CLUSTER_FROM = 40;      // desde este numero de buses en el mapa se agrupan
const FEW_ROUTES = 8;         // con mas rutas que esto no se listan chips ni se pintan todas con el mismo peso
const ROUTE_MENU_MAX = 60;    // resultados visibles del selector de ruta (el resto se alcanza escribiendo)

const INCIDENT_LABELS = {
    delay: "Retraso", missed_stop: "Parada omitida", route_deviation: "Desvío de ruta",
    incomplete_trip: "Recorrido incompleto", gps_lost: "Pérdida de señal GPS", accident: "Accidente o avería", other: "Otra incidencia",
};
const INCIDENT_CHIP = {
    delay: "warn", missed_stop: "bad", route_deviation: "dev", incomplete_trip: "bad", gps_lost: "idle", accident: "bad", other: "idle",
};
const INCIDENT_ICON = {
    delay: "fa-clock-o", missed_stop: "fa-times-circle", route_deviation: "fa-random",
    incomplete_trip: "fa-ban", gps_lost: "fa-signal", accident: "fa-warning", other: "fa-info-circle",
};

const reducedMotion = () => window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

export class FleetDashboard extends Component {
    static template = "fleet_traccar.Dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.mapRef = useRef("map");
        this.chartPieRef = useRef("chartPie");
        this.chartBarRef = useRef("chartBar");
        this.chartLineRef = useRef("chartLine");
        this.routeMenuRef = useRef("routeMenu");
        this.routeInputRef = useRef("routeInput");
        this.state = useState({
            loading: true, error: false, data: null, days: 7, boardDate: null, routeId: null,
            boardFilter: "all", boardQ: "", boardLimit: 40, selectedLive: null, mapError: false,
            routeMenuOpen: false, routeQuery: "",
        });
        this.map = null;
        this.layers = {};
        this.charts = {};
        this._chartSig = "";
        this.timer = null;
        this.searchTimer = null;
        this._drawn = { sig: "" };

        useExternalListener(window, "pointerdown", (ev) => {
            if (this.state.routeMenuOpen && this.routeMenuRef.el && !this.routeMenuRef.el.contains(ev.target)) {
                this.state.routeMenuOpen = false;
            }
        });

        onMounted(async () => {
            await this.load();
            this.timer = setInterval(() => this.load(true), REFRESH_MS);
        });
        onPatched(() => {
            if (this.state.data) {
                this.renderMap();
                this.renderCharts();
            }
        });
        onWillUnmount(() => {
            clearInterval(this.timer);
            clearTimeout(this.searchTimer);
            this._destroyCharts();
            if (this.map) {
                this.map.remove();
                this.map = null;
            }
        });
    }

    // ------------------------------------------------------------ datos
    async load(silent = false) {
        if (!silent) {
            this.state.loading = !this.state.data;
        }
        try {
            const data = await this.orm.call("transport.dashboard", "get_data", [], {
                days: this.state.days,
                board_date: this.state.boardDate,
                route_id: this.state.routeId,
                board_limit: this.state.boardLimit,
                board_filter: this.state.boardFilter,
                board_q: this.state.boardQ,
            });
            this.state.data = data;
            this.state.error = false;
        } catch (e) {
            console.error("Panel de transporte:", e);
            this.state.error = true;
        }
        this.state.loading = false;
    }

    get serviceKpis() {
        const s = this.state.data.service;
        return [
            { key: "punctuality", label: "Puntualidad", k: s.punctuality, hint: "Recorridos terminados sin retraso ni incumplimiento" },
            { key: "avg_delay", label: "Retraso promedio", k: s.avg_delay, hint: "Promedio de minutos, solo en recorridos con retraso" },
            { key: "stops", label: "Paradas cumplidas", k: s.stops, hint: "Paradas visitadas sobre paradas programadas" },
            { key: "deviations", label: "Desviaciones", k: s.deviations, hint: "Recorridos que salieron del trazado autorizado" },
            { key: "incidents", label: "Incidencias", k: s.incidents, hint: "Eventos detectados en los recorridos del periodo" },
        ];
    }

    get gpsKpis() {
        const g = this.state.data.gps;
        return [
            { key: "valid", label: "Posiciones válidas", k: g.valid, hint: "Posiciones GPS marcadas como válidas sobre el total recibido", drill: true },
            { key: "gaps", label: "Huecos de señal", k: g.gaps, hint: "Más de 10 minutos sin recibir posición", drill: true },
            { key: "jumps", label: "Saltos de posición", k: g.jumps, hint: "Dos posiciones seguidas que implican más de 120 km/h", drill: false },
        ];
    }

    // ------------------------------------------------------------ selector de ruta con buscador
    get selectedRoute() {
        const id = this.state.routeId;
        return id && this.state.data ? this.state.data.routes_index.find((r) => r.id === id) : null;
    }

    get routeResults() {
        const all = this.state.data ? this.state.data.routes_index : [];
        const q = this.state.routeQuery.trim().toLowerCase();
        const found = q ? all.filter((r) => r.code.toLowerCase().includes(q) || r.name.toLowerCase().includes(q)) : all;
        return { items: found.slice(0, ROUTE_MENU_MAX), total: found.length };
    }

    toggleRouteMenu() {
        this.state.routeMenuOpen = !this.state.routeMenuOpen;
        this.state.routeQuery = "";
        if (this.state.routeMenuOpen) {
            setTimeout(() => this.routeInputRef.el && this.routeInputRef.el.focus(), 0);
        }
    }

    onRouteKey(ev) {
        if (ev.key === "Escape") {
            this.state.routeMenuOpen = false;
        } else if (ev.key === "Enter") {
            const first = this.routeResults.items[0];
            if (first) {
                this.setRoute(first.id);
            }
        }
    }

    setDays(days) {
        this.state.days = days;
        this.load();
    }

    setRoute(id) {
        this.state.routeId = id;
        this.state.routeMenuOpen = false;
        this.state.boardDate = null;
        this.state.boardLimit = 40;
        this.state.selectedLive = null;
        this.load();
    }

    // ------------------------------------------------------------ pizarra: filtros, busqueda y paginacion
    setBoardFilter(flt) {
        this.state.boardFilter = this.state.boardFilter === flt && flt !== "all" ? "all" : flt;
        this.state.boardLimit = 40;
        this.load();
    }

    onBoardSearch(ev) {
        const value = ev.target.value;
        clearTimeout(this.searchTimer);
        this.searchTimer = setTimeout(() => {
            this.state.boardQ = value;
            this.state.boardLimit = 40;
            this.load();
        }, 300);
    }

    clearBoardSearch() {
        this.state.boardQ = "";
        this.state.boardLimit = 40;
        const input = document.querySelector(".ut-search input");
        if (input) {
            input.value = "";
        }
        this.load();
    }

    moreBoard() {
        this.state.boardLimit = Math.min(this.state.boardLimit + 40, 400);
        this.load();
    }

    moveBoard(date) {
        if (!date) {
            return;
        }
        this.state.boardDate = date;
        this.state.boardLimit = 40;
        this.load();
    }

    get boardChips() {
        const s = this.state.data.board.summary;
        return [
            { key: "all", label: "Todos", n: s.total },
            { key: "live", label: "En curso", n: s.live },
            { key: "delayed", label: "Con retraso", n: s.delayed + s.live_late },
            { key: "missed", label: "Paradas omitidas", n: s.missed },
            { key: "deviation", label: "Con desvío", n: s.deviations },
        ];
    }

    // ------------------------------------------------------------ barra de estado del dia
    get incidentMix() {
        const mix = this.state.data.ops.incident_mix || {};
        const rows = Object.keys(mix).map((type) => ({
            type, n: mix[type], label: INCIDENT_LABELS[type] || type,
            chip: INCIDENT_CHIP[type] || "idle", icon: INCIDENT_ICON[type] || "fa-info-circle",
        }));
        const max = Math.max(1, ...rows.map((r) => r.n));
        return rows.sort((a, b) => b.n - a.n).map((r) => ({ ...r, pct: Math.max(3, Math.round((r.n / max) * 100)) }));
    }

    punctualityClass(pct) {
        return pct >= 90 ? "ok" : pct >= 75 ? "warn" : "bad";
    }

    get dayStatus() {
        const s = this.state.data.board.summary;
        const finished = s.ok + s.delayed + s.missed;
        const parts = [
            { key: "ok", label: "A tiempo", n: s.ok, cls: "ok", flt: "all" },
            { key: "delayed", label: "Con retraso", n: s.delayed, cls: "warn", flt: "delayed" },
            { key: "missed", label: "Parada omitida", n: s.missed, cls: "bad", flt: "missed" },
            { key: "live", label: "En curso", n: s.live, cls: "live", flt: "live" },
            { key: "scheduled", label: "Programados", n: s.scheduled, cls: "idle", flt: "all" },
            { key: "cancelled", label: "Cancelados", n: s.cancelled, cls: "muted", flt: "all" },
        ];
        const total = parts.reduce((a, p) => a + p.n, 0) || 1;
        return {
            parts: parts.map((p) => ({ ...p, w: p.n ? Math.max(1.5, (p.n / total) * 100) : 0 })),
            finished,
            pct: finished ? Math.round((s.ok / finished) * 100) : null,
            ok: s.ok,
            total: s.total,
        };
    }

    pickStatus(part) {
        if (!part.n) {
            return;
        }
        this.state.boardFilter = part.flt;
        this.state.boardLimit = 40;
        this.load();
        const el = document.querySelector(".ut-boardcard");
        if (el && el.scrollIntoView) {
            el.scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth", block: "start" });
        }
    }

    // ------------------------------------------------------------ formatos
    hm(iso) {
        return iso ? deserializeDateTime(iso).toFormat("HH:mm") : "—";
    }

    dateLabel(iso) {
        if (!iso) {
            return "";
        }
        const [y, m, d] = iso.split("-").map(Number);
        const label = new Date(y, m - 1, d).toLocaleDateString("es-EC", { weekday: "long", day: "numeric", month: "long" });
        return label.charAt(0).toUpperCase() + label.slice(1);
    }

    shortDate(iso) {
        const [y, m, d] = iso.split("-").map(Number);
        return new Date(y, m - 1, d).toLocaleDateString("es-EC", { day: "numeric", month: "short" });
    }

    ago(iso) {
        if (!iso) {
            return "sin datos";
        }
        const mins = Math.max(0, Math.round((Date.now() - deserializeDateTime(iso).toMillis()) / 60000));
        if (mins < 1) {
            return "ahora";
        }
        if (mins < 60) {
            return `hace ${mins} min`;
        }
        const h = Math.round(mins / 60);
        if (h < 48) {
            return `hace ${h} h`;
        }
        return `hace ${Math.round(h / 24)} días`;
    }

    plural(n, one, many) {
        return n === 1 ? one : many;
    }

    num(v, digits = 1) {
        if (v === null || v === undefined || v === false) {
            return "—";
        }
        return Number(v).toLocaleString("es-EC", { maximumFractionDigits: digits, minimumFractionDigits: 0 });
    }

    // ------------------------------------------------------------ tendencia
    trend(k) {
        if (!k || k.value === null || k.value === undefined || k.prev === null || k.prev === undefined) {
            return null;
        }
        const delta = k.value - k.prev;
        if (Math.abs(delta) < 0.05) {
            return { cls: "flat", icon: "fa-minus", text: "sin cambio" };
        }
        const improved = (k.better === "up" && delta > 0) || (k.better === "down" && delta < 0);
        const unit = k.unit === "%" ? " pts" : k.unit === "min" ? " min" : "";
        const sign = delta > 0 ? "+" : "−";
        return {
            cls: improved ? "good" : "bad",
            icon: delta > 0 ? "fa-caret-up" : "fa-caret-down",
            text: `${sign}${this.num(Math.abs(delta))}${unit}`,
        };
    }

    // ------------------------------------------------------------ estados
    rowStatus(r) {
        if (r.state === "cancelled") {
            return { cls: "idle", icon: "fa-ban", label: "Cancelado" };
        }
        if (r.state === "draft") {
            return { cls: "idle", icon: "fa-clock-o", label: "Programado" };
        }
        if (r.state === "in_progress") {
            const delayed = r.delay > 0;
            return { cls: delayed ? "warn" : "live", icon: delayed ? "fa-clock-o" : "fa-bus", label: delayed ? "En curso con retraso" : "En curso" };
        }
        if (r.missed > 0) {
            return { cls: "bad", icon: "fa-times-circle", label: r.missed > 1 ? `Paradas omitidas (${r.missed})` : "Parada omitida" };
        }
        if (r.delay > 0) {
            return { cls: "warn", icon: "fa-clock-o", label: "Retraso" };
        }
        return { cls: "ok", icon: "fa-check-circle", label: "A tiempo" };
    }

    rowDelay(r) {
        return r.state === "in_progress" || r.state === "completed" ? r.delay : 0;
    }

    incidentChip(type) {
        return INCIDENT_CHIP[type] || "idle";
    }

    incidentLabel(type) {
        return INCIDENT_LABELS[type] || type;
    }

    incidentIcon(type) {
        return INCIDENT_ICON[type] || "fa-info-circle";
    }

    stopClass(live, i) {
        const s = live.stops[i];
        const next = live.stops.findIndex((x) => x.status === "pending");
        const base = { visited: "visited", delayed: "delayed", missed: "missed" }[s.status] || "pending";
        return base + (i === next ? " ut-st--next" : "");
    }

    stopName(s) {
        return s.name.replace(/^\d+\.\s*/, "");
    }

    stopMeta(s) {
        if (s.status === "missed") {
            return "omitida";
        }
        if (s.status === "delayed") {
            return `${this.hm(s.actual)} · +${this.num(s.delay)} min`;
        }
        if (s.status === "visited") {
            return this.hm(s.actual);
        }
        return this.hm(s.sched);
    }

    liveSummary(live) {
        const done = live.stops.filter((s) => s.status !== "pending").length;
        return `${done} de ${live.stops.length} paradas`;
    }

    // ------------------------------------------------------------ navegación y detalle
    openAction(xmlid) {
        this.action.doAction(xmlid);
    }

    openRecord(model, id) {
        if (id) {
            this.action.doAction({ type: "ir.actions.act_window", res_model: model, res_id: id, views: [[false, "form"]], target: "current" });
        }
    }

    openLiveTrips() {
        const route = this.state.routeId ? [["route_id", "=", this.state.routeId]] : [];
        this.action.doAction({
            type: "ir.actions.act_window", name: "Recorridos en curso", res_model: "transport.trip",
            views: [[false, "list"], [false, "form"]], domain: [["state", "=", "in_progress"], ...route],
        });
    }

    openBoardDay() {
        const b = this.state.data.board;
        const route = this.state.routeId ? [["route_id", "=", this.state.routeId]] : [];
        this.action.doAction({
            type: "ir.actions.act_window", name: `Recorridos del ${this.shortDate(b.date)}`, res_model: "transport.trip",
            views: [[false, "list"], [false, "form"]], domain: [["date", "=", b.date], ...route],
        });
    }

    _tripDomain(extra = []) {
        const r = this.state.data.range;
        const route = this.state.routeId ? [["route_id", "=", this.state.routeId]] : [];
        return [["state", "=", "completed"], ["date", ">=", r.from], ["date", "<=", r.to], ...route, ...extra];
    }

    _incidentDomain(extra = []) {
        const r = this.state.data.range;
        const route = this.state.routeId ? [["route_id", "=", this.state.routeId]] : [];
        return [["trip_id.state", "=", "completed"], ["trip_id.date", ">=", r.from], ["trip_id.date", "<=", r.to], ...route, ...extra];
    }

    drill(key) {
        const lbl = `últimos ${this.state.days} días`;
        const trips = (name, domain, context = {}) =>
            this.action.doAction({
                type: "ir.actions.act_window", name: `${name} (${lbl})`, res_model: "transport.trip",
                views: [[false, "list"], [false, "form"]], domain, context,
            });
        const incidents = (name, domain) =>
            this.action.doAction({
                type: "ir.actions.act_window", name: `${name} (${lbl})`, res_model: "transport.trip.incident",
                views: [[false, "list"], [false, "form"]], domain,
            });
        switch (key) {
            case "punctuality":
                return trips("Puntualidad de recorridos", this._tripDomain(), { search_default_group_compliance: 1 });
            case "avg_delay":
                return trips("Recorridos con retraso", this._tripDomain([["delay_minutes", ">", 0]]));
            case "stops":
                return trips("Cobertura de paradas", this._tripDomain([["stop_completion_rate", "<", 100]]));
            case "deviations":
                return incidents("Desvíos de ruta", this._incidentDomain([["incident_type", "=", "route_deviation"]]));
            case "incidents":
                return incidents("Incidencias", this._incidentDomain());
            case "gaps":
                return incidents("Pérdidas de señal GPS", this._incidentDomain([["incident_type", "=", "gps_lost"]]));
            case "valid":
                return this.action.doAction({
                    type: "ir.actions.act_window", name: `Posiciones GPS inválidas (${lbl})`, res_model: "transport.trip.point",
                    views: [[false, "list"]],
                    domain: [["trip_id.state", "=", "completed"], ["trip_id.date", ">=", this.state.data.range.from], ["trip_id.date", "<=", this.state.data.range.to], ["is_valid", "=", false]],
                });
        }
    }

    focusLive(live) {
        this.state.selectedLive = live.id;
        if (this.map && live.lat) {
            this.map.flyTo([live.lat, live.lon], 15, { duration: reducedMotion() ? 0 : 0.6 });
        }
    }

    // ------------------------------------------------------------ mapa
    async renderMap() {
        const data = this.state.data;
        if (!data || !this.mapRef.el) {
            return;
        }
        try {
            if (!window.L) {
                await Promise.all([loadCSS(LEAFLET_CSS), loadJS(LEAFLET_JS)]);
            }
            if (data.map.vehicles.length > CLUSTER_FROM && !window.L.markerClusterGroup) {
                await loadJS(CLUSTER_JS);
            }
        } catch (e) {
            if (!this.state.mapError) {
                this.state.mapError = true;
            }
            return;
        }
        const L = window.L;
        if (!this.map) {
            this.map = L.map(this.mapRef.el, { zoomControl: true, scrollWheelZoom: false }).setView(AMBATO, 12);
            L.tileLayer(TILES, {
                maxZoom: 19, className: "ut-tiles",
                attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
            }).addTo(this.map);
            this.layers.routes = L.layerGroup().addTo(this.map);
            this.layers.stops = L.layerGroup().addTo(this.map);
            this.layers.vehicles = L.layerGroup().addTo(this.map);
        }
        this.map.invalidateSize();
        const sig = data.map.routes.length + ":" + data.route_id;
        if (this._drawn.sig !== sig) {
            this._drawRoutes(data.map.routes, data.route_id);
            this._drawn.sig = sig;
        }
        this._drawVehicles(data.map.vehicles);
    }

    _drawRoutes(routes, selectedId) {
        const L = window.L;
        this.layers.routes.clearLayers();
        this.layers.stops.clearLayers();
        const many = routes.length > FEW_ROUTES;
        const focus = [];
        const sorted = [...routes].sort((a, b) => (a.id === selectedId) - (b.id === selectedId));   // la elegida al frente
        for (const r of sorted) {
            if (!r.path.length) {
                continue;
            }
            const isSel = selectedId && r.id === selectedId;
            const dim = selectedId && !isSel;
            if (isSel || !many) {
                L.polyline(r.path, { color: "#ffffff", weight: isSel ? 10 : 9, opacity: 0.95 }).addTo(this.layers.routes);
            }
            const line = L.polyline(r.path, {
                color: dim ? "#a9b2bf" : isSel ? "#1b4f9c" : r.color, weight: isSel ? 6 : many ? 3 : 5, opacity: dim ? 0.5 : isSel ? 1 : many ? 0.65 : 0.9,
            }).bindTooltip(`${r.code} · ${r.name}`, { sticky: true });
            line.on("click", () => this.setRoute(r.id));
            line.addTo(this.layers.routes);
            if (isSel) {
                focus.push(...r.path);
                for (const s of r.stops) {
                    L.circleMarker([s.lat, s.lon], { radius: 7, color: "#1b4f9c", weight: 3, fillColor: "#ffffff", fillOpacity: 1 })
                        .bindTooltip(s.name)
                        .addTo(this.layers.stops);
                }
            } else if (!selectedId) {
                focus.push(...r.path);
            }
        }
        if (!many && !selectedId) {
            for (const r of routes) {
                for (const s of r.stops) {
                    L.circleMarker([s.lat, s.lon], { radius: 6, color: r.color, weight: 3, fillColor: "#ffffff", fillOpacity: 1 })
                        .bindTooltip(s.name)
                        .addTo(this.layers.stops);
                }
            }
        }
        if (focus.length) {
            this.map.fitBounds(focus, { padding: [24, 24] });
        }
    }

    _drawVehicles(vehicles) {
        const L = window.L;
        this.layers.vehicles.clearLayers();
        const cluster = vehicles.length > CLUSTER_FROM && L.markerClusterGroup;
        const group = cluster
            ? L.markerClusterGroup({
                maxClusterRadius: 42, showCoverageOnHover: false, spiderfyOnMaxZoom: true,
                iconCreateFunction: (c) => L.divIcon({ html: `<div class="ut-cluster">${c.getChildCount()}</div>`, className: "", iconSize: [38, 38] }),
            })
            : this.layers.vehicles;
        for (const v of vehicles) {
            const icon = L.divIcon({
                className: "",
                html: `<div class="ut-bus ${v.live ? (v.late ? "ut-bus--late" : "ut-bus--live") : ""}"><i class="fa fa-bus"></i></div>`,
                iconSize: [30, 30], iconAnchor: [15, 15],
            });
            const detail = v.live
                ? `${v.plate} · ${v.route_code} · ${this.num(v.speed, 0)} km/h${v.late ? " · con retraso" : ""}`
                : `${v.plate} · detenido · ${this.ago(v.ts)}`;
            L.marker([v.lat, v.lon], { icon, zIndexOffset: v.live ? 1000 : 0 })
                .bindTooltip(detail, { direction: "top", offset: [0, -14] })
                .on("click", () => (v.trip_id ? this.openRecord("transport.trip", v.trip_id) : this.openRecord("fleet.vehicle", v.id)))
                .addTo(group);
        }
        if (cluster) {
            group.addTo(this.layers.vehicles);
        }
    }

    // ------------------------------------------------------------ graficos Chart.js v2.9.4
    _destroyCharts() {
        for (const key of Object.keys(this.charts)) {
            if (this.charts[key]) {
                this.charts[key].destroy();
                this.charts[key] = null;
            }
        }
    }

    async renderCharts() {
        const data = this.state.data;
        const chartsData = data && data.charts;
        if (!chartsData) {
            return;
        }
        const sig = JSON.stringify({
            p: data.period,
            r: data.route_id,
            c: chartsData,
            hasPie: Boolean(this.chartPieRef.el),
            hasBar: Boolean(this.chartBarRef.el),
            hasLine: Boolean(this.chartLineRef.el),
        });
        if (this._chartSig === sig) {
            return;
        }
        try {
            if (!window.Chart) {
                await loadJS(CHART_JS);
            }
        } catch (e) {
            console.warn("No se pudo cargar Chart.js:", e);
            return;
        }
        const Chart = window.Chart;
        if (!Chart) {
            return;
        }
        this._chartSig = sig;
        this._destroyCharts();

        const comp = chartsData.compliance || {};
        if (this.chartPieRef.el && data.service && data.service.trips) {
            this.charts.pie = new Chart(this.chartPieRef.el.getContext("2d"), {
                type: "doughnut",
                data: {
                    labels: ["Puntual", "Con retraso", "Incumplido"],
                    datasets: [{
                        data: [comp.compliant || 0, comp.delayed || 0, comp.non_compliant || 0],
                        backgroundColor: ["#1e9e5a", "#e69d24", "#d64545"],
                        borderColor: "#ffffff",
                        borderWidth: 2,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutoutPercentage: 58,
                    legend: { position: "bottom", labels: { boxWidth: 12, padding: 14, fontColor: "#2b3644" } },
                    tooltips: {
                        callbacks: {
                            label: (item, d) => {
                                const vals = d.datasets[0].data;
                                const total = vals.reduce((a, b) => a + b, 0) || 1;
                                const val = vals[item.index] || 0;
                                return ` ${d.labels[item.index]}: ${val} (${Math.round((val * 100) / total)}%)`;
                            },
                        },
                    },
                },
            });
        }

        const vehs = chartsData.by_vehicle || [];
        if (this.chartBarRef.el && vehs.length) {
            this.charts.bar = new Chart(this.chartBarRef.el.getContext("2d"), {
                type: "bar",
                data: {
                    labels: vehs.map((v) => v.plate),
                    datasets: [
                        { label: "Puntual", data: vehs.map((v) => v.compliant), backgroundColor: "#1e9e5a" },
                        { label: "Con retraso", data: vehs.map((v) => v.delayed), backgroundColor: "#e69d24" },
                        { label: "Incumplido", data: vehs.map((v) => v.non_compliant), backgroundColor: "#d64545" },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    legend: { position: "bottom", labels: { boxWidth: 12, padding: 14, fontColor: "#2b3644" } },
                    scales: {
                        xAxes: [{ stacked: true, gridLines: { display: false } }],
                        yAxes: [{ stacked: true, ticks: { beginAtZero: true, precision: 0 } }],
                    },
                },
            });
        }

        const daily = chartsData.daily || [];
        if (this.chartLineRef.el && daily.length) {
            this.charts.line = new Chart(this.chartLineRef.el.getContext("2d"), {
                type: "line",
                data: {
                    labels: daily.map((d) => d.label),
                    datasets: [
                        {
                            label: "Total recorridos",
                            data: daily.map((d) => d.total),
                            borderColor: "#1b4f9c",
                            backgroundColor: "rgba(27, 79, 156, 0.10)",
                            borderWidth: 2.5,
                            pointRadius: 3.5,
                            fill: true,
                            lineTension: 0.25,
                        },
                        {
                            label: "Puntuales",
                            data: daily.map((d) => d.compliant),
                            borderColor: "#1e9e5a",
                            backgroundColor: "transparent",
                            borderWidth: 2.5,
                            pointRadius: 3.5,
                            fill: false,
                            lineTension: 0.25,
                        },
                        {
                            label: "Incidencias",
                            data: daily.map((d) => d.incidents),
                            borderColor: "#d64545",
                            backgroundColor: "transparent",
                            borderDash: [5, 4],
                            borderWidth: 2,
                            pointRadius: 3,
                            fill: false,
                            lineTension: 0.25,
                        },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    legend: { position: "bottom", labels: { boxWidth: 12, padding: 14, fontColor: "#2b3644" } },
                    tooltips: { mode: "index", intersect: false },
                    scales: {
                        xAxes: [{ gridLines: { display: false } }],
                        yAxes: [{ ticks: { beginAtZero: true, precision: 0 } }],
                    },
                },
            });
        }
    }
}

registry.category("actions").add("fleet_traccar.dashboard", FleetDashboard);
