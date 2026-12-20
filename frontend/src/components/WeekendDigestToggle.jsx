import { useEffect, useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Switch } from './ui/switch';
import { useAuth } from '../context/AuthContext';

const API = process.env.REACT_APP_BACKEND_URL;

export const WeekendDigestToggle = () => {
  const { token } = useAuth();
  const [enabled, setEnabled] = useState(null);
  useEffect(() => {
    axios.get(`${API}/api/me/weekend-digest`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => setEnabled(r.data.enabled)).catch(() => {});
  }, [token]);
  if (enabled === null) return null;

  const change = async (v) => {
    setEnabled(v);
    try {
      await axios.put(`${API}/api/me/weekend-digest`, { enabled: v }, { headers: { Authorization: `Bearer ${token}` } });
      toast.success(v ? 'Email du jeudi activé' : 'Email du jeudi désactivé');
    } catch { setEnabled(!v); toast.error('Enregistrement impossible'); }
  };

  return (
    <div className="glassmorphism rounded-2xl p-5 flex items-center justify-between gap-3" data-testid="weekend-digest-settings">
      <div>
        <p className="font-semibold">✉️ Email du jeudi</p>
        <p className="text-sm text-muted-foreground">Les sorties du week-end autour de vous, chaque jeudi à 12h30.</p>
      </div>
      <Switch checked={enabled} onCheckedChange={change} data-testid="weekend-digest-toggle" />
    </div>
  );
};
