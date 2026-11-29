import React, { useEffect, useState } from 'react';
import { CheckCircle2, AlertTriangle, X } from 'lucide-react';
import { TraccarService } from '../services/traccarApi';

interface SettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSave: (user: string, pass: string) => void;
}

type Status = { type: 'idle' | 'testing' | 'success' | 'error'; message: string };

/** Credenciales de Traccar: se guardan solo en este navegador (localStorage), nunca en el código. */
export const SettingsModal: React.FC<SettingsModalProps> = ({ isOpen, onClose, onSave }) => {
  const [user, setUser] = useState(() => localStorage.getItem('traccar_user') || '');
  const [password, setPassword] = useState(() => localStorage.getItem('traccar_pass') || '');
  const [status, setStatus] = useState<Status>({ type: 'idle', message: '' });

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const test = async () => {
    setStatus({ type: 'testing', message: 'Probando conexión…' });
    TraccarService.setCredentials(user, password);
    try {
      const devices = await TraccarService.getDevices();
      setStatus({ type: 'success', message: `Conexión correcta: ${devices.length} dispositivo(s) en Traccar.` });
    } catch (err: any) {
      setStatus({ type: 'error', message: `No se pudo conectar: ${err?.message || 'revisa el usuario, la contraseña y que Traccar esté encendido.'}` });
    }
  };

  const save = () => {
    localStorage.setItem('traccar_user', user);
    localStorage.setItem('traccar_pass', password);
    TraccarService.setCredentials(user, password);
    onSave(user, password);
    onClose();
  };

  return (
    <div className="fixed inset-0 z-[2000] flex items-center justify-center bg-ink/40 p-4" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div role="dialog" aria-modal="true" aria-labelledby="settings-title" className="ut-panel ut-fade-in w-full max-w-md p-5">
        <div className="mb-4 flex items-start justify-between gap-3">
          <div>
            <h2 id="settings-title" className="text-base font-bold text-ink">Conexión con Traccar</h2>
            <p className="mt-0.5 text-xs text-muted">Se guardan solo en este navegador.</p>
          </div>
          <button type="button" onClick={onClose} className="rounded-md p-1 text-muted hover:bg-idle-weak hover:text-ink" aria-label="Cerrar">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-3">
          <label className="block text-xs font-semibold text-text">
            Usuario (correo)
            <input
              type="email"
              autoComplete="username"
              value={user}
              onChange={(e) => setUser(e.target.value)}
              placeholder="usuario@correo.com"
              className="mt-1 h-9 w-full rounded-lg border border-line-strong bg-white px-3 text-sm font-normal text-ink placeholder:text-idle"
            />
          </label>
          <label className="block text-xs font-semibold text-text">
            Contraseña
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 h-9 w-full rounded-lg border border-line-strong bg-white px-3 text-sm font-normal text-ink"
            />
          </label>
        </div>

        {status.type !== 'idle' && (
          <p
            role="status"
            className={`mt-3 flex items-start gap-2 rounded-lg px-3 py-2 text-xs ${
              status.type === 'success' ? 'bg-ok-weak text-ok-ink' : status.type === 'error' ? 'bg-bad-weak text-bad-ink' : 'bg-idle-weak text-muted'
            }`}
          >
            {status.type === 'success' && <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />}
            {status.type === 'error' && <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />}
            <span>{status.message}</span>
          </p>
        )}

        <div className="mt-5 flex justify-end gap-2">
          <button type="button" className="ut-btn" onClick={test} disabled={status.type === 'testing' || !user || !password}>
            Probar conexión
          </button>
          <button type="button" className="ut-btn ut-btn--primary" onClick={save} disabled={!user || !password}>
            Guardar
          </button>
        </div>
      </div>
    </div>
  );
};
