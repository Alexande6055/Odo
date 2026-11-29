import React, { useState } from 'react';
import { ChevronDown, ChevronUp, Compass } from 'lucide-react';
import type { StopPoint } from '../types/traccar';

interface StopsListOverlayProps {
  stops: StopPoint[];
  routeName?: string;
  onSelectStop: (stop: StopPoint) => void;
  onFitAllStops: () => void;
}

type Tone = 'ok' | 'warn' | 'bad' | 'idle';

const TONE: Record<string, { tone: Tone; label: (s: StopPoint) => string; dot: string; line: string }> = {
  visited: { tone: 'ok', label: () => 'A tiempo', dot: 'border-ok bg-ok text-white', line: 'bg-ok' },
  delayed: { tone: 'warn', label: (s) => `+${s.delay || 0} min`, dot: 'border-warn bg-warn text-white', line: 'bg-warn' },
  missed: { tone: 'bad', label: () => 'Omitida', dot: 'border-bad bg-bad text-white', line: 'bg-bad' },
  pending: { tone: 'idle', label: () => 'Pendiente', dot: 'border-line-strong bg-white text-ink', line: 'bg-line-strong' },
};

/** Barra lineal tipo metro: una línea con estaciones (paradas), avance y estado por parada. */
export const StopsListOverlay: React.FC<StopsListOverlayProps> = ({ stops, routeName, onSelectStop, onFitAllStops }) => {
  const [isExpanded, setIsExpanded] = useState(() => typeof window === 'undefined' || window.innerWidth >= 640);

  if (!stops || stops.length === 0) return null;

  const done = stops.filter((s) => s.status === 'visited' || s.status === 'delayed').length;
  const delayed = stops.filter((s) => s.status === 'delayed').length;
  const missed = stops.filter((s) => s.status === 'missed').length;
  const rate = Math.round((done / stops.length) * 100);

  return (
    <section
      aria-label="Paradas de la ruta"
      className="ut-panel ut-fade-in w-[320px] max-w-full overflow-hidden max-sm:w-full"
    >
      <button
        type="button"
        onClick={() => setIsExpanded(!isExpanded)}
        aria-expanded={isExpanded}
        className="flex w-full items-center justify-between gap-3 border-b border-line px-4 py-3 text-left hover:bg-surface"
      >
        <span className="min-w-0">
          <span className="block truncate text-sm font-bold text-ink">{routeName || 'Paradas de la ruta'}</span>
          <span className="mt-0.5 block text-xs text-muted">
            {done} de {stops.length} paradas · {rate}% cumplido
          </span>
        </span>
        {isExpanded ? <ChevronUp className="h-4 w-4 shrink-0 text-muted" /> : <ChevronDown className="h-4 w-4 shrink-0 text-muted" />}
      </button>

      {isExpanded && (
        <div className="max-h-[360px] overflow-y-auto px-4 pb-3 pt-3 max-sm:max-h-[40vh]">
          <ol className="m-0 list-none p-0">
            {stops.map((stop, idx) => {
              const seq = stop.seq || idx + 1;
              const t = TONE[stop.status || 'pending'] || TONE.pending;
              const isLast = idx === stops.length - 1;
              return (
                <li key={idx} className="relative flex gap-3 pb-1">
                  {!isLast && <span className={`absolute left-[11px] top-6 bottom-[-4px] w-[3px] rounded ${t.line}`} aria-hidden />}
                  <span className={`z-[1] mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-[3px] text-[11px] font-bold ${t.dot}`}>{seq}</span>
                  <button
                    type="button"
                    onClick={() => onSelectStop(stop)}
                    title="Ver esta parada en el mapa"
                    className="mb-2 flex min-w-0 flex-1 items-start justify-between gap-2 rounded-lg px-2 py-1 text-left hover:bg-surface"
                  >
                    <span className="min-w-0">
                      <span className="block truncate text-[13px] font-semibold text-ink">{stop.name}</span>
                      <span className="block text-xs text-muted">
                        {stop.schedTime ? `Prevista ${stop.schedTime}` : ''}
                        {stop.actualTime ? ` · llegó ${stop.actualTime}` : ''}
                      </span>
                    </span>
                    <span className="ut-chip shrink-0" data-tone={t.tone}>
                      {t.label(stop)}
                    </span>
                  </button>
                </li>
              );
            })}
          </ol>

          <div className="mt-1 flex items-center justify-between border-t border-line pt-3 text-xs text-muted">
            <span>
              {delayed} con retraso · {missed} omitidas
            </span>
            <button type="button" className="ut-btn" onClick={onFitAllStops}>
              <Compass className="h-3.5 w-3.5" aria-hidden /> Ver todo
            </button>
          </div>
        </div>
      )}
    </section>
  );
};
