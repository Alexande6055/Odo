import { useState, useEffect, useRef } from 'react';
import { Map } from './components/Map';
import { Header } from './components/Header';
import { VehicleCard } from './components/VehicleCard';
import { PlaybackControls } from './components/PlaybackControls';
import { SettingsModal } from './components/SettingsModal';
import { StopsListOverlay } from './components/StopsListOverlay';
import type { Device, Position, RoutePoint, MapTileLayer, StopPoint } from './types/traccar';
import { TraccarService } from './services/traccarApi';

export function App() {
  const queryParams = new URLSearchParams(window.location.search);
  const paramDeviceId = queryParams.get('deviceId');
  const paramImei = queryParams.get('imei');
  const paramRouteName = queryParams.get('routeName') || '';
  const isIframe = window.self !== window.top || queryParams.get('compact') === 'true';
  const autoRoute = queryParams.get('autoRoute') === 'true';

  // Credentials from query params or localStorage
  const paramUser = queryParams.get('user');
  const paramPass = queryParams.get('pass');
  if (paramUser) localStorage.setItem('traccar_user', paramUser);
  if (paramPass) localStorage.setItem('traccar_pass', paramPass);

  const initialUser = paramUser || localStorage.getItem('traccar_user') || '';
  const initialPass = paramPass || localStorage.getItem('traccar_pass') || '';
  TraccarService.setCredentials(initialUser, initialPass);

  let initialStops: StopPoint[] = [];
  const paramStops = queryParams.get('stops');
  if (paramStops) {
    try {
      initialStops = JSON.parse(paramStops);
    } catch (e) {
      console.warn('Error parsing stops param:', e);
    }
  }
  const [stops] = useState<StopPoint[]>(initialStops);
  const [isStopsVisible, setIsStopsVisible] = useState(initialStops.length > 0);
  const [selectedStop, setSelectedStop] = useState<StopPoint | null>(null);
  const [fitAllTrigger, setFitAllTrigger] = useState(0);

  const [devices, setDevices] = useState<Device[]>([]);
  const [positions, setPositions] = useState<Position[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState<number | null>(
    paramDeviceId ? Number(paramDeviceId) : null
  );

  const [route, setRoute] = useState<RoutePoint[]>([]);
  const [playbackIndex, setPlaybackIndex] = useState<number | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [speedMultiplier, setSpeedMultiplier] = useState(1);
  const [isLoadingRoute, setIsLoadingRoute] = useState(false);

  const [tileLayer, setTileLayer] = useState<MapTileLayer>(() => {
    const saved = localStorage.getItem('map_tile_layer') as MapTileLayer | null;
    return saved && saved !== 'dark' ? saved : 'light';
  });
  const [autoCenter, setAutoCenter] = useState(true);
  const [isConnected, setIsConnected] = useState(false);
  const isDemoModeParam = queryParams.get('demo') === 'true';
  const [isDemoMode, setIsDemoMode] = useState(isDemoModeParam);
  const [isSettingsOpen, setIsSettingsOpen] = useState(!isDemoModeParam && !(initialUser && initialPass));

  const playbackTimerRef = useRef<any>(null);

  useEffect(() => {
    TraccarService.setCredentials(initialUser, initialPass);
  }, []);

  const fetchLiveTrackingData = async () => {
    if (isDemoMode) return;

    try {
      const [fetchedDevices, fetchedPositions] = await Promise.all([
        TraccarService.getDevices(),
        TraccarService.getPositions(),
      ]);

      if (fetchedDevices && fetchedDevices.length > 0) {
        setDevices(fetchedDevices);
        setIsConnected(true);

        if (paramImei && !selectedDeviceId) {
          const matched = fetchedDevices.find((d) => d.uniqueId === paramImei);
          if (matched) {
            setSelectedDeviceId(matched.id);
          }
        }
      } else {
        setIsConnected(false);
      }

      if (fetchedPositions) {
        setPositions(fetchedPositions);
      }
    } catch (err) {
      console.warn('Error fetching live Traccar data:', err);
      setIsConnected(false);
    }
  };

  useEffect(() => {
    if (isDemoMode) {
      loadDemoData();
      return;
    }

    fetchLiveTrackingData();
    const interval = setInterval(fetchLiveTrackingData, 5000);

    const unsubscribeWs = TraccarService.connectWebSocket(
      (newPositions) => {
        setPositions((prev) => {
          const posMap: Record<number, Position> = {};
          prev.forEach((p) => {
            posMap[p.deviceId] = p;
          });
          newPositions.forEach((p) => {
            posMap[p.deviceId] = p;
          });
          return Object.values(posMap);
        });
        setIsConnected(true);
      },
      (newDevices) => {
        setDevices(newDevices);
      }
    );

    return () => {
      clearInterval(interval);
      unsubscribeWs();
    };
  }, [isDemoMode, paramImei]);

  const loadDemoData = () => {
    const { device, route: demoRoute } = TraccarService.generateDemoRoute();
    setDevices([device]);
    setSelectedDeviceId(device.id);

    const latestPt = demoRoute[demoRoute.length - 1];
    setPositions([
      {
        id: 99991,
        deviceId: device.id,
        latitude: latestPt.latitude,
        longitude: latestPt.longitude,
        speed: latestPt.speed / 1.852,
        course: latestPt.course,
        fixTime: latestPt.fixTime,
        deviceTime: latestPt.fixTime,
        attributes: {
          batteryLevel: latestPt.batteryLevel,
          ignition: latestPt.ignition,
        },
      },
    ]);

    setRoute(demoRoute);
    setPlaybackIndex(0);
    setIsPlaying(true);
    setIsConnected(true);
  };

  const handleToggleDemoMode = () => {
    if (!isDemoMode) {
      setIsDemoMode(true);
      loadDemoData();
    } else {
      setIsDemoMode(false);
      setRoute([]);
      setPlaybackIndex(null);
      setIsPlaying(false);
      fetchLiveTrackingData();
    }
  };

  const handleLoadRoute = async () => {
    if (!selectedDeviceId) return;

    if (isDemoMode) {
      const { route: demoRoute } = TraccarService.generateDemoRoute();
      setRoute(demoRoute);
      setPlaybackIndex(0);
      setIsPlaying(true);
      return;
    }

    setIsLoadingRoute(true);
    try {
      const now = new Date();
      const yesterday = new Date(now.getTime() - 24 * 60 * 60 * 1000);
      const points = await TraccarService.getRoute(
        selectedDeviceId,
        yesterday.toISOString(),
        now.toISOString()
      );

      if (points && points.length > 0) {
        setRoute(points);
        setPlaybackIndex(0);
      } else {
        alert('No se encontraron registros de recorrido para este vehículo en las últimas 24 horas.');
      }
    } catch (err) {
      console.error('Error loading route:', err);
      alert('Error al consultar el recorrido desde Traccar.');
    } finally {
      setIsLoadingRoute(false);
    }
  };

  useEffect(() => {
    if (!isPlaying || playbackIndex === null || route.length === 0) {
      if (playbackTimerRef.current) clearInterval(playbackTimerRef.current);
      return;
    }

    const intervalMs = Math.max(80, 1000 / speedMultiplier);

    playbackTimerRef.current = setInterval(() => {
      setPlaybackIndex((prev) => {
        if (prev === null) return 0;
        if (prev >= route.length - 1) {
          setIsPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, intervalMs);

    return () => {
      if (playbackTimerRef.current) clearInterval(playbackTimerRef.current);
    };
  }, [isPlaying, speedMultiplier, route.length]);

  useEffect(() => {
    if (autoRoute && selectedDeviceId && !isDemoMode && route.length === 0) {
      handleLoadRoute();
    }
  }, [autoRoute, selectedDeviceId, isDemoMode]);

  const selectedDevice = devices.find((d) => d.id === selectedDeviceId);
  const selectedPosition = positions.find((p) => p.deviceId === selectedDeviceId);

  return (
    <div className="relative flex h-full w-full flex-col overflow-hidden bg-surface font-sans">
      <Header
        devices={devices}
        selectedDeviceId={selectedDeviceId}
        tileLayer={tileLayer}
        isConnected={isConnected}
        isDemoMode={isDemoMode}
        isCompact={isIframe}
        routeName={paramRouteName}
        hasStops={stops.length > 0}
        isStopsVisible={isStopsVisible}
        onToggleStops={() => setIsStopsVisible(!isStopsVisible)}
        onSelectDevice={(id) => {
          setSelectedDeviceId(id);
          setRoute([]);
          setPlaybackIndex(null);
          setIsPlaying(false);
        }}
        onTileLayerChange={(layer) => {
          setTileLayer(layer);
          localStorage.setItem('map_tile_layer', layer);
        }}
        onToggleDemoMode={handleToggleDemoMode}
        onOpenSettings={() => setIsSettingsOpen(true)}
      />

      <div className="relative min-h-0 w-full flex-1">
        <Map
          devices={devices}
          positions={positions}
          selectedDeviceId={selectedDeviceId}
          route={route}
          playbackIndex={playbackIndex}
          tileLayer={tileLayer}
          autoCenter={autoCenter}
          stops={stops}
          selectedStop={selectedStop}
          fitAllTrigger={fitAllTrigger}
          onSelectDevice={(deviceId) => {
            setSelectedDeviceId(deviceId);
          }}
        />

        {/* Paneles flotantes: se apilan en celular y se reparten en escritorio */}
        <div className="pointer-events-none absolute inset-0 z-[990] flex flex-col justify-between gap-3 p-3">
          <div className="flex items-start justify-between gap-3 max-sm:flex-col max-sm:items-stretch max-sm:gap-2">
            <div className="pointer-events-auto max-sm:order-1">
        {selectedDevice && (
          <VehicleCard
            device={selectedDevice}
            position={selectedPosition}
            hasRoute={route.length > 0}
            isLoadingRoute={isLoadingRoute}
            onLoadRoute={handleLoadRoute}
            onCenterMap={() => setAutoCenter((prev) => !prev)}
          />
        )}
            </div>
            <div className="pointer-events-auto max-sm:order-2">
        {stops.length > 0 && isStopsVisible && (
          <StopsListOverlay
            stops={stops}
            routeName={paramRouteName}
            onSelectStop={(stop) => {
              setSelectedStop(stop);
            }}
            onFitAllStops={() => {
              setFitAllTrigger((prev) => prev + 1);
            }}
          />
        )}
            </div>
          </div>
          <div className="pointer-events-auto">
        {route.length > 0 && playbackIndex !== null && (
          <PlaybackControls
            route={route}
            currentIndex={playbackIndex}
            isPlaying={isPlaying}
            speedMultiplier={speedMultiplier}
            onPlayPause={() => setIsPlaying(!isPlaying)}
            onReset={() => {
              setPlaybackIndex(0);
              setIsPlaying(false);
            }}
            onSeek={(idx) => setPlaybackIndex(idx)}
            onSpeedChange={(speed) => setSpeedMultiplier(speed)}
            onClose={() => {
              setRoute([]);
              setPlaybackIndex(null);
              setIsPlaying(false);
            }}
          />
        )}
          </div>
        </div>
      </div>

      <SettingsModal
        isOpen={isSettingsOpen}
        onClose={() => setIsSettingsOpen(false)}
        onSave={(user, pass) => {
          TraccarService.setCredentials(user, pass);
          fetchLiveTrackingData();
        }}
      />
    </div>
  );
}

export default App;
