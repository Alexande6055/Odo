import React, { useState } from 'react';
import { Bus, ChevronDown, ChevronUp, Focus, Route as RouteIcon } from 'lucide-react';
import type { Device, Position } from '../types/traccar';
import { knotsToKmh } from '../services/traccarApi';

interface VehicleCardProps {
  device: Device;
  position?: Position;
  hasRoute: boolean;
  isLoadingRoute: boolean;
  onLoadRoute: () => void;
  onCenterMap: () => void;
}

function agoLabel(iso?: string): string {
  if (!iso) return 'sin datos';
  const mins = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 60000));
  if (mins < 1) return 'ahora';
  if (mins < 60) return `hace ${mins} min`;
  const h = Math.round(mins / 60);
  return h < 48 ? `hace ${h} h` : `hace ${Math.round(h / 24)} días`;
}

export const VehicleCard: React.FC<VehicleCardProps> = ({ device, position, hasRoute, isLoadingRoute, onLoadRoute, onCenterMap }) => {
  const [isCollapsed, setIsCollapsed] = useState(() => typeof window !== 'undefined' && window.innerWidth < 640);

  const speedKmh = position ? knotsToKmh(position.speed) : 0;
  const isOnline = device.status === 'online';
  const isMoving = speedKmh > 3;
  const battery = position?.attributes?.batteryLevel ?? device.attributes?.batteryLevel;
  const ignition = position?.attributes?.ignition ?? device.attributes?.ignition;
  const tone = isOnline ? (isMoving ? 'ok' : 'idle') : 'idle';
  const stateLabel = isOnline ? (isMoving ? 'En movimiento' : 'Detenido') : 'Sin conexión';

  return (
    <section
      aria-label={`Vehículo ${device.name}`}
      className="ut-panel ut-fade-in w-[300px] max-w-full p-3 max-sm:w-full"
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex min-w-0 items-center gap-2.5">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand text-white">
            <Bus className="h-4 w-4" aria-hidden />
          </span>
          <div className="min-w-0">
            <h3 className="truncate text-sm font-bold text-ink">{device.name}</h3>
            <p className="truncate text-xs text-muted">IMEI {device.uniqueId}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setIsCollapsed(!isCollapsed)}
          aria-expanded={!isCollapsed}
          aria-label={isCollapsed ? 'Mostrar detalle' : 'Ocultar detalle'}
          className="rounded-md p-1 text-muted hover:bg-idle-weak hover:text-ink"
        >
          {isCollapsed ? <ChevronDown className="h-4 w-4" /> : <ChevronUp className="h-4 w-4" />}
        </button>
      </div>

      {!isCollapsed && (
        <>
          <div className="mt-3 flex items-end justify-between gap-3 border-t border-line pt-3">
            <div>
              <span className="text-3xl font-bold leading-none tracking-tight text-ink">{speedKmh}</span>
              <span className="ml-1 text-xs font-semibold text-muted">km/h</span>
            </div>
            <div className="text-right">
              <span className="ut-chip" data-tone={tone}>
                <span className={`h-2 w-2 rounded-full ${tone === 'ok' ? 'bg-ok' : 'bg-idle'}`} aria-hidden />
                {stateLabel}
              </span>
              <p className="mt-1 text-xs text-muted">
                Última señal {agoLabel(position?.fixTime)}
                {position?.fixTime && <> · {new Date(position.fixTime).toLocaleTimeString('es-EC', { hour: '2-digit', minute: '2-digit' })}</>}
              </p>
            </div>
          </div>

          {position && (
            <details className="mt-3 rounded-lg border border-line bg-surface px-3 py-2 text-xs">
              <summary className="cursor-pointer font-semibold text-text">Detalle de la posición</summary>
              <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-text">
                <dt className="text-muted">Latitud</dt>
                <dd className="text-right font-semibold">{position.latitude.toFixed(6)}</dd>
                <dt className="text-muted">Longitud</dt>
                <dd className="text-right font-semibold">{position.longitude.toFixed(6)}</dd>
                <dt className="text-muted">Rumbo</dt>
                <dd className="text-right font-semibold">{Math.round(position.course || 0)}°</dd>
                {battery !== undefined && (
                  <>
                    <dt className="text-muted">Batería</dt>
                    <dd className="text-right font-semibold">{battery}%</dd>
                  </>
                )}
                {ignition !== undefined && (
                  <>
                    <dt className="text-muted">Motor</dt>
                    <dd className="text-right font-semibold">{ignition ? 'Encendido' : 'Apagado'}</dd>
                  </>
                )}
              </dl>
            </details>
          )}

          <div className="mt-3 flex gap-2">
            <button type="button" className="ut-btn flex-1 justify-center" onClick={onCenterMap} title="Seguir al vehículo en el mapa">
              <Focus className="h-3.5 w-3.5" aria-hidden /> Centrar
            </button>
            <button
              type="button"
              className={`ut-btn flex-1 justify-center ${hasRoute ? '' : 'ut-btn--primary'}`}
              onClick={onLoadRoute}
              disabled={isLoadingRoute}
            >
              <RouteIcon className="h-3.5 w-3.5" aria-hidden />
              {isLoadingRoute ? 'Cargando…' : hasRoute ? 'Ver recorrido' : 'Cargar recorrido'}
            </button>
          </div>
        </>
      )}
    </section>
  );
};
