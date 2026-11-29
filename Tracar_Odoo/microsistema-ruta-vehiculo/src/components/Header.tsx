import React from 'react';
import { Layers, Settings, FlaskConical, Bus, ChevronDown, ListOrdered } from 'lucide-react';
import type { Device, MapTileLayer } from '../types/traccar';

interface HeaderProps {
  devices: Device[];
  selectedDeviceId: number | null;
  tileLayer: MapTileLayer;
  isConnected: boolean;
  isDemoMode: boolean;
  isCompact: boolean;
  routeName?: string;
  hasStops?: boolean;
  isStopsVisible?: boolean;
  onToggleStops?: () => void;
  onSelectDevice: (deviceId: number | null) => void;
  onTileLayerChange: (layer: MapTileLayer) => void;
  onToggleDemoMode: () => void;
  onOpenSettings: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  devices,
  selectedDeviceId,
  tileLayer,
  isConnected,
  isDemoMode,
  isCompact,
  routeName,
  hasStops,
  isStopsVisible,
  onToggleStops,
  onSelectDevice,
  onTileLayerChange,
  onToggleDemoMode,
  onOpenSettings,
}) => {
  return (
    <header className="relative z-[1000] flex h-12 w-full shrink-0 items-center justify-between gap-2 border-b border-line bg-white px-3 sm:px-4">
      <div className="flex min-w-0 flex-1 items-center gap-2 sm:gap-3">
        {!isCompact && (
          <div className="hidden shrink-0 items-center gap-2 sm:flex">
            <span className="rounded bg-[#b3262e] px-1.5 py-0.5 text-[10px] font-extrabold tracking-wide text-white">UTA</span>
            <h1 className="text-sm font-bold text-ink">Mapa en vivo</h1>
            {isDemoMode && <span className="ut-chip" data-tone="warn">Simulación</span>}
          </div>
        )}

        {routeName && (
          <span className="ut-chip hidden max-w-[240px] truncate md:inline-flex" data-tone="live" title={routeName}>
            <span className="truncate">{routeName}</span>
          </span>
        )}

        <div className="relative min-w-0 shrink">
          <Bus className="pointer-events-none absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted" aria-hidden />
          {devices.length > 12 ? (
            /* Con muchos buses un desplegable no sirve: caja de busqueda con sugerencias nativas. */
            <>
              <input
                aria-label="Buscar vehículo"
                list="ut-devices"
                placeholder={`Buscar entre ${devices.length} buses`}
                defaultValue={devices.find((d) => d.id === selectedDeviceId)?.name ?? ''}
                key={selectedDeviceId ?? 'all'}
                onChange={(e) => {
                  const v = e.target.value.trim().toLowerCase();
                  if (!v) return onSelectDevice(null);
                  const match = devices.find((d) => d.name.toLowerCase() === v);
                  if (match) onSelectDevice(match.id);
                }}
                className="ut-select"
                style={{ paddingRight: 10 }}
              />
              <datalist id="ut-devices">
                {devices.map((d) => (
                  <option key={d.id} value={d.name} />
                ))}
              </datalist>
            </>
          ) : (
            <>
              <select
                aria-label="Vehículo"
                value={selectedDeviceId ?? ''}
                onChange={(e) => {
                  const val = e.target.value;
                  onSelectDevice(val ? Number(val) : null);
                }}
                className="ut-select"
              >
                <option value="">Todos los vehículos ({devices.length})</option>
                {devices.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name}
                    {d.status === 'online' ? ' · en línea' : ''}
                  </option>
                ))}
              </select>
              <ChevronDown className="pointer-events-none absolute right-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted" aria-hidden />
            </>
          )}
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
        {hasStops && onToggleStops && (
          <button type="button" className="ut-btn" aria-pressed={!!isStopsVisible} onClick={onToggleStops} title="Mostrar u ocultar la lista de paradas">
            <ListOrdered className="h-3.5 w-3.5" aria-hidden />
            <span className="hidden sm:inline">Paradas</span>
          </button>
        )}

        <span className="ut-chip" data-tone={isConnected ? 'ok' : 'idle'} role="status">
          <span className={`h-2 w-2 rounded-full ${isConnected ? 'bg-ok' : 'bg-idle'}`} aria-hidden />
          <span className="hidden sm:inline">{isConnected ? 'En vivo' : 'Sin conexión'}</span>
        </span>

        <div className="relative hidden sm:block">
          <Layers className="pointer-events-none absolute left-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted" aria-hidden />
          <select
            aria-label="Capa del mapa"
            value={tileLayer}
            onChange={(e) => onTileLayerChange(e.target.value as MapTileLayer)}
            className="ut-select"
            title="Cambiar capa del mapa"
          >
            <option value="light">Calles (suave)</option>
            <option value="streets">Calles OSM</option>
            <option value="satellite">Satélite</option>
          </select>
          <ChevronDown className="pointer-events-none absolute right-2 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted" aria-hidden />
        </div>

        <button type="button" className="ut-btn hidden sm:inline-flex" aria-pressed={isDemoMode} onClick={onToggleDemoMode} title="Alternar simulación de recorrido para pruebas">
          <FlaskConical className="h-3.5 w-3.5" aria-hidden />
          <span className="hidden md:inline">{isDemoMode ? 'Usar datos reales' : 'Simular'}</span>
        </button>

        <button type="button" className="ut-btn px-2" onClick={onOpenSettings} aria-label="Ajustes de conexión con Traccar" title="Ajustes de conexión con Traccar">
          <Settings className="h-4 w-4" aria-hidden />
        </button>
      </div>
    </header>
  );
};
