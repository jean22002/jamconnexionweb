import { useEffect, useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { BellRing, Loader2 } from 'lucide-react';
import { Switch } from './ui/switch';
import { Button } from './ui/button';
import { useAuth } from '../context/AuthContext';

const API = process.env.REACT_APP_BACKEND_URL;
const KINDS = [
  { key: 'concert', label: '🎶 Concerts' },
  { key: 'jams', label: '🎸 Bœufs' },
  { key: 'karaoke', label: '🎤 Karaokés' },
  { key: 'spectacle', label: '🎭 Spectacles' },
];
const Pill = ({ active, onClick, children, testId }) => (
  <button type="button" onClick={onClick} aria-pressed={active} data-testid={testId}
    className={`px-3 py-1.5 rounded-full text-sm border transition-colors ${active ? 'bg-primary/20 border-primary text-white' : 'border-white/10 text-muted-foreground hover:text-white'}`}>
    {children}
  </button>
);

export const NearbyAlertSettings = () => {
  const { token } = useAuth();
  const headers = { Authorization: `Bearer ${token}` };
  const [cfg, setCfg] = useState(null);
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    axios.get(`${API}/api/melomanes/me/nearby-alerts`, { headers }).then((r) => setCfg(r.data)).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);
  if (!cfg) return null;

  const set = (patch) => setCfg({ ...cfg, ...patch });
  const toggleKind = (k) => set({ kinds: cfg.kinds.includes(k) ? cfg.kinds.filter((x) => x !== k) : [...cfg.kinds, k] });
  const save = async () => {
    if (cfg.enabled && (!cfg.kinds.length || !(cfg.notification || cfg.email))) {
      return toast.error('Choisissez au moins un type d\'événement et un moyen d\'alerte');
    }
    setSaving(true);
    try {
      const { has_city, ...body } = cfg;
      await axios.put(`${API}/api/melomanes/me/nearby-alerts`, body, { headers });
      toast.success('Alertes enregistrées');
    } catch { toast.error('Enregistrement impossible'); }
    setSaving(false);
  };

  return (
    <div className="border border-white/10 rounded-xl p-4 space-y-4" data-testid="nearby-alert-settings">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="font-semibold flex items-center gap-2"><BellRing className="w-4 h-4 text-primary" />Alertes près de chez moi</p>
          <p className="text-xs text-muted-foreground">Soyez prévenu quand un événement est ajouté autour de vous.</p>
        </div>
        <Switch checked={cfg.enabled} onCheckedChange={(v) => set({ enabled: v })} data-testid="nearby-alerts-enabled" />
      </div>
      {!cfg.has_city && <p className="text-xs text-amber-300" data-testid="nearby-alerts-no-city">Ajoutez votre ville dans votre profil pour recevoir les alertes.</p>}
      {cfg.enabled && (
        <>
          <div className="space-y-2">
            <p className="text-sm">Types d'événements</p>
            <div className="flex flex-wrap gap-2">
              {KINDS.map((k) => <Pill key={k.key} active={cfg.kinds.includes(k.key)} onClick={() => toggleKind(k.key)} testId={`nearby-alerts-kind-${k.key}`}>{k.label}</Pill>)}
            </div>
          </div>
          <div className="space-y-2">
            <p className="text-sm">Rayon</p>
            <div className="flex gap-2">
              {[10, 30, 50].map((r) => <Pill key={r} active={cfg.radius === r} onClick={() => set({ radius: r })} testId={`nearby-alerts-radius-${r}`}>{r} km</Pill>)}
            </div>
          </div>
          <div className="space-y-2">
            <p className="text-sm">Recevoir par</p>
            <div className="flex gap-2">
              <Pill active={cfg.notification} onClick={() => set({ notification: !cfg.notification })} testId="nearby-alerts-channel-notification">🔔 Notification</Pill>
              <Pill active={cfg.email} onClick={() => set({ email: !cfg.email })} testId="nearby-alerts-channel-email">✉️ Email</Pill>
            </div>
          </div>
        </>
      )}
      <div className="flex items-center justify-between gap-3 pt-2 border-t border-white/10">
        <div>
          <p className="text-sm">✉️ Email du jeudi</p>
          <p className="text-xs text-muted-foreground">Les sorties du week-end autour de vous, chaque jeudi à 12h30.</p>
        </div>
        <Switch checked={cfg.weekend_digest !== false} onCheckedChange={(v) => set({ weekend_digest: v })} data-testid="weekend-digest-toggle" />
      </div>
      <Button onClick={save} disabled={saving} size="sm" className="rounded-full" data-testid="nearby-alerts-save">
        {saving && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}Enregistrer
      </Button>
    </div>
  );
};
