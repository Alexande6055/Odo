import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import { MarkerClusterGroup } from 'leaflet.markercluster';
import type { Device, Position, RoutePoint, MapTileLayer, StopPoint } from '../types/traccar';
import { knotsToKmh } from '../services/traccarApi';

interface MapProps {
  devices: Device[];
  positions: Position[];
  selectedDeviceId: number | null;
  route: RoutePoint[];
  playbackIndex: number | null;
  tileLayer: MapTileLayer;
  autoCenter: boolean;
  stops?: StopPoint[];
  selectedStop?: StopPoint | null;
  fitAllTrigger?: number;
  onSelectDevice: (deviceId: number) => void;
}

// Capas base gratuitas (OpenStreetMap / Esri), sin claves de API. "light" y "dark" (valor
// heredado de versiones anteriores) usan las calles de OSM suavizadas para destacar rutas y buses.
const OSM = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';
const TILE_SERVERS: Record<MapTileLayer, { url: string; attribution: string; className?: string }> = {
  streets: { url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png', attribution: OSM },
  light: { url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png', attribution: OSM, className: 'ut-tiles' },
  dark: { url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png', attribution: OSM, className: 'ut-tiles' },
  satellite: {
    url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
    attribution: '&copy; Esri World Imagery',
  },
};

export const Map: React.FC<MapProps> = ({
  devices,
  positions,
  selectedDeviceId,
  route,
  playbackIndex,
  tileLayer,
  autoCenter,
  stops = [],
  selectedStop,
  fitAllTrigger,
  onSelectDevice,
}) => {
  const mapContainerRef = useRef<HTMLDivElement>(null);
  const mapInstanceRef = useRef<L.Map | null>(null);
  const tileLayerRef = useRef<L.TileLayer | null>(null);
  const markersGroupRef = useRef<L.LayerGroup | null>(null);
  const routeLayerRef = useRef<L.LayerGroup | null>(null);
  const stopsLayerRef = useRef<L.LayerGroup | null>(null);
  const playbackMarkerRef = useRef<L.Marker | null>(null);

  // Initialize Leaflet Map
  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return;

    // Coordenadas iniciales por defecto: Ambato, Ecuador (Universidad Técnica de Ambato)
    const map = L.map(mapContainerRef.current, {
      center: [-1.2543, -78.6228],
      zoom: 14,
      zoomControl: false,
    });

    L.control.zoom({ position: 'bottomright' }).addTo(map);

    const initialTiles = L.tileLayer(TILE_SERVERS[tileLayer].url, {
      attribution: TILE_SERVERS[tileLayer].attribution,
      className: TILE_SERVERS[tileLayer].className,
      maxZoom: 19,
    }).addTo(map);

    tileLayerRef.current = initialTiles;
    // Con muchos buses cercanos se agrupan (con 1 a 3 buses no cambia nada: se separan al acercar).
    const cluster = new MarkerClusterGroup({
      maxClusterRadius: 44,
      showCoverageOnHover: false,
      disableClusteringAtZoom: 16,
      iconCreateFunction: (c) =>
        L.divIcon({ html: `<div class="ut-cluster">${c.getChildCount()}</div>`, className: '', iconSize: [38, 38] }),
    });
    map.addLayer(cluster as unknown as L.Layer);
    markersGroupRef.current = cluster as unknown as L.LayerGroup;
    routeLayerRef.current = L.layerGroup().addTo(map);
    stopsLayerRef.current = L.layerGroup().addTo(map);

    mapInstanceRef.current = map;

    // Trigger invalidateSize to ensure tiles render immediately
    const initialTimer = setTimeout(() => {
      if (mapInstanceRef.current && mapContainerRef.current) {
        try {
          mapInstanceRef.current.invalidateSize();
        } catch {
          // ignore when unmounting
        }
      }
    }, 150);

    const resizeObserver = new ResizeObserver(() => {
      if (mapInstanceRef.current && mapContainerRef.current) {
        try {
          mapInstanceRef.current.invalidateSize();
        } catch {
          // ignore when unmounting or container detached
        }
      }
    });

    if (mapContainerRef.current) {
      resizeObserver.observe(mapContainerRef.current);
    }

    return () => {
      clearTimeout(initialTimer);
      resizeObserver.disconnect();
      if (mapInstanceRef.current) {
        try {
          mapInstanceRef.current.remove();
        } catch {
          // ignore unmount errors
        }
        mapInstanceRef.current = null;
      }
    };
  }, []);

  // Update Tile Layer
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (tileLayerRef.current) {
      map.removeLayer(tileLayerRef.current);
    }

    const newTiles = L.tileLayer(TILE_SERVERS[tileLayer].url, {
      attribution: TILE_SERVERS[tileLayer].attribution,
      className: TILE_SERVERS[tileLayer].className,
      maxZoom: 19,
    }).addTo(map);

    tileLayerRef.current = newTiles;
    map.invalidateSize();
  }, [tileLayer]);

  // Update Devices & Realtime Markers
  useEffect(() => {
    const map = mapInstanceRef.current;
    const markersGroup = markersGroupRef.current;
    if (!map || !markersGroup) return;

    markersGroup.clearLayers();

    const deviceMap: Record<number, Device> = {};
    devices.forEach((d) => {
      deviceMap[d.id] = d;
    });

    const bounds: L.LatLngExpression[] = [];

    const activePositions = selectedDeviceId
      ? positions.filter((p) => p.deviceId === selectedDeviceId)
      : positions;

    activePositions.forEach((pos) => {
      if (!pos.latitude || !pos.longitude) return;

      const device = deviceMap[pos.deviceId];
      const isSelected = selectedDeviceId === pos.deviceId;
      const speedKmh = knotsToKmh(pos.speed);
      const isMoving = speedKmh > 3;
      const isOnline = device?.status === 'online';
      const course = pos.course || 0;

      bounds.push([pos.latitude, pos.longitude]);

      const pinState = isOnline ? (isMoving ? 'moving' : 'stopped') : 'offline';
      const iconHtml = `
        <div class="relative flex items-center justify-center cursor-pointer">
          <div class="ut-bus-pin" data-state="${pinState}" data-selected="${isSelected}">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="transform: rotate(${course}deg)">
              <path d="M12 19V5m0 0l-4 4m4-4l4 4" />
            </svg>
          </div>
          <div class="ut-bus-label">${device?.name || `Dispositivo ${pos.deviceId}`}</div>
        </div>
      `;

      const customIcon = L.divIcon({
        html: iconHtml,
        className: 'vehicle-marker-wrapper',
        iconSize: [34, 34],
        iconAnchor: [17, 17],
      });

      const marker = L.marker([pos.latitude, pos.longitude], { icon: customIcon });

      marker.on('click', () => {
        onSelectDevice(pos.deviceId);
      });

      const popupContent = `
        <div style="padding:12px 14px;min-width:200px;font-size:12px;color:#2b3644">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px">
            <strong style="font-size:14px;color:#16202c">${device?.name || 'Vehículo'}</strong>
            <span class="ut-chip" data-tone="${isOnline && isMoving ? 'ok' : 'idle'}">${isOnline ? (isMoving ? 'En movimiento' : 'Detenido') : 'Sin conexión'}</span>
          </div>
          <div style="display:grid;grid-template-columns:auto 1fr;gap:4px 12px">
            <span style="color:#5b6776">Velocidad</span><b style="text-align:right">${speedKmh} km/h</b>
            <span style="color:#5b6776">Rumbo</span><b style="text-align:right">${Math.round(course)}°</b>
            <span style="color:#5b6776">IMEI</span><b style="text-align:right">${device?.uniqueId || 'N/D'}</b>
            <span style="color:#5b6776">Última señal</span><b style="text-align:right">${pos.fixTime ? new Date(pos.fixTime).toLocaleTimeString('es-EC', { hour: '2-digit', minute: '2-digit' }) : 'reciente'}</b>
          </div>
        </div>
      `;

      marker.bindPopup(popupContent, { className: 'ut-popup' });
      markersGroup.addLayer(marker);
    });

    if (autoCenter && bounds.length > 0 && playbackIndex === null) {
      if (bounds.length === 1) {
        map.panTo(bounds[0]);
      } else {
        map.fitBounds(L.latLngBounds(bounds), { padding: [50, 50], maxZoom: 16 });
      }
    }
  }, [devices, positions, selectedDeviceId, autoCenter, playbackIndex]);

  // Render Route Polyline & Endpoints
  useEffect(() => {
    const map = mapInstanceRef.current;
    const routeLayer = routeLayerRef.current;
    if (!map || !routeLayer) return;

    routeLayer.clearLayers();

    if (!route || route.length === 0) return;

    const latLngs: L.LatLngExpression[] = route.map((pt) => [pt.latitude, pt.longitude]);

    const routeOutline = L.polyline(latLngs, {
      color: '#ffffff',
      weight: 9,
      opacity: 0.95,
      lineCap: 'round',
      lineJoin: 'round',
    });

    const routeLine = L.polyline(latLngs, {
      color: '#1b4f9c',
      weight: 5,
      opacity: 0.95,
      lineCap: 'round',
      lineJoin: 'round',
    });

    routeLayer.addLayer(routeOutline);
    routeLayer.addLayer(routeLine);

    // Start Pin (Green)
    const startPt = route[0];
    const startIcon = L.divIcon({
      html: `<div class="ut-end-pin">A</div>`,
      className: 'route-start-marker',
      iconSize: [24, 24],
      iconAnchor: [12, 12],
    });
    const startMarker = L.marker([startPt.latitude, startPt.longitude], { icon: startIcon });
    startMarker.bindPopup('<div style="padding:8px 12px;font-size:12px"><b>Inicio del recorrido</b></div>', { className: 'ut-popup' });
    routeLayer.addLayer(startMarker);

    // End Pin (Red/Flag)
    const endPt = route[route.length - 1];
    const endIcon = L.divIcon({
      html: `<div class="ut-end-pin">B</div>`,
      className: 'route-end-marker',
      iconSize: [24, 24],
      iconAnchor: [12, 12],
    });
    const endMarker = L.marker([endPt.latitude, endPt.longitude], { icon: endIcon });
    endMarker.bindPopup('<div style="padding:8px 12px;font-size:12px"><b>Fin del recorrido</b></div>', { className: 'ut-popup' });
    routeLayer.addLayer(endMarker);

    if (autoCenter && playbackIndex === null) {
      map.fitBounds(L.latLngBounds(latLngs), { padding: [60, 60], maxZoom: 16 });
    }
  }, [route]);

  // Render University Route Stops (Puntos de Control UTA)
  useEffect(() => {
    const map = mapInstanceRef.current;
    const stopsLayer = stopsLayerRef.current;
    if (!map || !stopsLayer) return;

    stopsLayer.clearLayers();
    if (!stops || stops.length === 0) return;

    const bounds: L.LatLngExpression[] = [];

    stops.forEach((stop, index) => {
      if (!stop.lat || !stop.lon) return;
      bounds.push([stop.lat, stop.lon]);

      const seqNum = stop.seq || index + 1;
      const status = stop.status || 'pending';
      const statusText =
        status === 'visited' ? 'A tiempo' : status === 'delayed' ? `Con retraso (${stop.delay || 0} min)` : status === 'missed' ? 'Parada omitida' : 'Pendiente';
      const tone = status === 'visited' ? 'ok' : status === 'delayed' ? 'warn' : status === 'missed' ? 'bad' : 'idle';

      const stopIcon = L.divIcon({
        html: `<div class="ut-stop-pin" data-status="${status}">${seqNum}</div>`,
        className: 'university-stop-marker',
        iconSize: [26, 26],
        iconAnchor: [13, 13],
      });

      const marker = L.marker([stop.lat, stop.lon], { icon: stopIcon });

      const popupHtml = `
        <div style="padding:12px 14px;min-width:200px;font-size:12px;color:#2b3644">
          <strong style="display:block;margin-bottom:6px;font-size:13px;color:#16202c">${seqNum}. ${stop.name}</strong>
          <span class="ut-chip" data-tone="${tone}">${statusText}</span>
          ${stop.schedTime ? `<div style="margin-top:6px">Prevista <b>${stop.schedTime}</b></div>` : ''}
          ${stop.actualTime ? `<div>Llegada real <b>${stop.actualTime}</b></div>` : ''}
        </div>
      `;

      marker.bindPopup(popupHtml, { className: 'ut-popup' });
      stopsLayer.addLayer(marker);
    });

    if (autoCenter && bounds.length > 0 && (!route || route.length === 0)) {
      map.fitBounds(L.latLngBounds(bounds), { padding: [60, 60], maxZoom: 16 });
    }
  }, [stops, autoCenter, route]);

  // Handle Playback Marker Animation
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (playbackIndex === null || !route || route.length === 0 || !route[playbackIndex]) {
      if (playbackMarkerRef.current) {
        map.removeLayer(playbackMarkerRef.current);
        playbackMarkerRef.current = null;
      }
      return;
    }

    const currentPoint = route[playbackIndex];
    const latLng: L.LatLngExpression = [currentPoint.latitude, currentPoint.longitude];

    const playbackIconHtml = `
      <div class="relative flex items-center justify-center">
        <div class="ut-play-pin">
          <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" style="transform: rotate(${currentPoint.course}deg)">
            <path d="M12 2L4.5 20.29l.71.71L12 18l6.79 3 .71-.71z"/>
          </svg>
        </div>
        <div class="ut-play-speed">${currentPoint.speed} km/h</div>
      </div>
    `;

    const playbackIcon = L.divIcon({
      html: playbackIconHtml,
      className: 'playback-active-marker',
      iconSize: [40, 40],
      iconAnchor: [20, 20],
    });

    if (!playbackMarkerRef.current) {
      playbackMarkerRef.current = L.marker(latLng, { icon: playbackIcon, zIndexOffset: 1000 }).addTo(map);
    } else {
      playbackMarkerRef.current.setLatLng(latLng);
      playbackMarkerRef.current.setIcon(playbackIcon);
    }

    map.panTo(latLng, { animate: true, duration: 0.3 });
  }, [playbackIndex, route]);

  // Smoothly pan & zoom to selected stop
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || !selectedStop || !selectedStop.lat || !selectedStop.lon) return;
    map.flyTo([selectedStop.lat, selectedStop.lon], 17, {
      duration: 1.2,
      easeLinearity: 0.25,
    });
  }, [selectedStop]);

  // Fit all bounds (stops + vehicles + route)
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || !fitAllTrigger) return;
    const allBounds: L.LatLngExpression[] = [];
    stops.forEach((s) => {
      if (s.lat && s.lon) allBounds.push([s.lat, s.lon]);
    });
    positions.forEach((p) => {
      if (p.latitude && p.longitude) allBounds.push([p.latitude, p.longitude]);
    });
    route.forEach((r) => {
      if (r.latitude && r.longitude) allBounds.push([r.latitude, r.longitude]);
    });
    if (allBounds.length > 0) {
      map.fitBounds(L.latLngBounds(allBounds), { padding: [60, 60], maxZoom: 16 });
    }
  }, [fitAllTrigger]);

  return (
    <div className="relative w-full h-full flex-1 min-h-[350px]">
      <div ref={mapContainerRef} className="absolute inset-0 w-full h-full" />

      {/* Leyenda */}
      <div className="ut-panel pointer-events-auto absolute bottom-4 left-3 z-[900] flex flex-wrap items-center gap-x-3 gap-y-1 px-3 py-1.5 text-xs text-text max-sm:hidden">
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-ok" aria-hidden />A tiempo</span>
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-warn" aria-hidden />Retraso</span>
        <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-bad" aria-hidden />Omitida</span>
        <span className="flex items-center gap-1.5"><span className="h-1 w-4 rounded bg-brand" aria-hidden />Recorrido</span>
      </div>
    </div>
  );
};
