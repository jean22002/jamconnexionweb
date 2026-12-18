import { useEffect, useState } from 'react';
import { WifiOff } from 'lucide-react';
import { useWebSocket } from '../hooks/useWebSocket';

const OFFLINE_DELAY_MS = 5000;

/** Badge discret affiché uniquement si le temps réel est coupé depuis plus de 5 s (Build 316). */
export default function WebSocketIndicator({ token }) {
  const { connected, connecting, error } = useWebSocket(token, {
    autoConnect: true,
    showToasts: false,
  });
  const [offline, setOffline] = useState(false);
  const down = !connected && !connecting;

  useEffect(() => {
    if (!down) {
      setOffline(false);
      return undefined;
    }
    const t = setTimeout(() => setOffline(true), OFFLINE_DELAY_MS);
    return () => clearTimeout(t);
  }, [down]);

  if (!token || !offline) return null;

  return (
    <div className="fixed bottom-4 right-4 z-50" data-testid="ws-offline-indicator">
      <div
        className="flex items-center gap-2 px-3 py-2 rounded-full text-xs font-medium backdrop-blur-sm border bg-red-500/20 border-red-500/30 text-red-400"
        title={error || 'Déconnecté'}
      >
        <WifiOff className="w-3 h-3" />
        <span>Hors ligne</span>
      </div>
    </div>
  );
}
