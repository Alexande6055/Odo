import React from 'react';
import { Pause, Play, RotateCcw, X } from 'lucide-react';
import type { RoutePoint } from '../types/traccar';

interface PlaybackControlsProps {
  route: RoutePoint[];
  currentIndex: number;
  isPlaying: boolean;
  speedMultiplier: number;
  onPlayPause: () => void;
  onReset: () => void;
  onSeek: (index: number) => void;
  onSpeedChange: (speed: number) => void;
  onClose: () => void;
}

export const PlaybackControls: React.FC<PlaybackControlsProps> = ({
  route,
  currentIndex,
  isPlaying,
  speedMultiplier,
  onPlayPause,
  onReset,
  onSeek,
  onSpeedChange,
  onClose,
}) => {
  if (!route || route.length === 0) return null;
  const point = route[currentIndex] || route[0];

  return (
    <section
      aria-label="Reproducción del recorrido"
      className="ut-panel ut-fade-in mx-auto w-full max-w-xl p-3 sm:p-4"
    >
      <div className="mb-2 flex items-center justify-between gap-3">
        <div className="flex min-w-0 items-baseline gap-3">
          <span>
            <span className="text-2xl font-bold leading-none text-ink">{point.speed}</span>
            <span className="ml-1 text-xs font-semibold text-muted">km/h</span>
          </span>
          <span className="text-sm font-semibold text-text">
            {point.fixTime ? new Date(point.fixTime).toLocaleTimeString('es-EC', { hour: '2-digit', minute: '2-digit', second: '2-digit' }) : '—'}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs text-muted">
            {currentIndex + 1} / {route.length}
          </span>
          <button type="button" onClick={onClose} className="rounded-md p-1 text-muted hover:bg-idle-weak hover:text-ink" aria-label="Cerrar reproductor" title="Cerrar reproductor">
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      <input
        type="range"
        min={0}
        max={route.length - 1}
        value={currentIndex}
        onChange={(e) => onSeek(Number(e.target.value))}
        aria-label="Posición en el recorrido"
        className="mb-3 h-2 w-full cursor-pointer accent-brand"
      />

      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <button type="button" className="ut-btn px-2" onClick={onReset} aria-label="Reiniciar recorrido" title="Reiniciar">
            <RotateCcw className="h-4 w-4" />
          </button>
          <button type="button" className="ut-btn ut-btn--primary" onClick={onPlayPause}>
            {isPlaying ? <Pause className="h-4 w-4" aria-hidden /> : <Play className="h-4 w-4" aria-hidden />}
            {isPlaying ? 'Pausar' : 'Reproducir'}
          </button>
        </div>

        <div className="flex items-center gap-1 rounded-lg bg-idle-weak p-1" role="group" aria-label="Velocidad de reproducción">
          {[1, 2, 5, 10].map((speed) => (
            <button
              key={speed}
              type="button"
              aria-pressed={speedMultiplier === speed}
              onClick={() => onSpeedChange(speed)}
              className={`rounded-md px-2 py-1 text-xs font-semibold ${speedMultiplier === speed ? 'bg-white text-brand shadow-sm' : 'text-muted hover:text-ink'}`}
            >
              {speed}x
            </button>
          ))}
        </div>
      </div>
    </section>
  );
};
