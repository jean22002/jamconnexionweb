import { useEffect, useState } from 'react';
import axios from 'axios';
import { Eye, RefreshCw } from 'lucide-react';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { Button } from './ui/button';

const API = process.env.REACT_APP_BACKEND_URL;
const CARDS = [
  { key: 'last_hour', label: 'Dernière heure' },
  { key: 'today', label: "Aujourd'hui" },
  { key: 'yesterday', label: 'Hier' },
  { key: 'month', label: 'Ce mois-ci' },
  { key: 'year', label: 'Cette année' },
  { key: 'total', label: 'Depuis le début' },
];
const VIEWS = [
  { key: 'hourly', label: "Par heure (aujourd'hui)" },
  { key: 'daily', label: 'Par jour (30 jours)' },
  { key: 'monthly', label: 'Par mois (12 mois)' },
];

const StatCard = ({ label, data, k }) => (
  <div className="glassmorphism rounded-xl p-4" data-testid={`visits-card-${k}`}>
    <p className="text-xs uppercase tracking-wider text-muted-foreground">{label}</p>
    <p className="font-heading font-bold text-3xl text-primary" data-testid={`visits-visitors-${k}`}>{data.visitors}</p>
    <p className="text-xs text-muted-foreground">visiteur(s) · {data.visits} visite(s)</p>
  </div>
);

// Build 324w — fréquentation du site
export const AdminVisits = ({ token }) => {
  const [stats, setStats] = useState(null);
  const [view, setView] = useState('hourly');
  const load = () => axios.get(`${API}/api/admin/visits`, { headers: { Authorization: `Bearer ${token}` } })
    .then((r) => setStats(r.data)).catch(() => {});
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  if (!stats) return <p className="text-muted-foreground" data-testid="visits-loading">Chargement…</p>;
  return (
    <div className="space-y-6" data-testid="admin-visits">
      <div className="flex items-center gap-2">
        <Eye className="w-5 h-5 text-primary" />
        <h3 className="font-heading font-semibold text-lg flex-1">Fréquentation du site</h3>
        <Button size="sm" variant="ghost" onClick={load} data-testid="visits-refresh-btn"><RefreshCw className="w-4 h-4 mr-1" /> Actualiser</Button>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        {CARDS.map((c) => <StatCard key={c.key} k={c.key} label={c.label} data={stats[c.key]} />)}
      </div>
      <div className="glassmorphism rounded-xl p-4 space-y-4">
        <div className="flex flex-wrap gap-2">
          {VIEWS.map((v) => (
            <Button key={v.key} size="sm" variant={view === v.key ? 'default' : 'outline'} className="rounded-full" onClick={() => setView(v.key)} data-testid={`visits-view-${v.key}`}>{v.label}</Button>
          ))}
        </div>
        <div className="h-72" data-testid="visits-chart">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={stats[view]}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
              <XAxis dataKey="label" tick={{ fontSize: 11, fill: '#aaa' }} />
              <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#aaa' }} />
              <Tooltip contentStyle={{ background: '#140a24', border: '1px solid #333' }} formatter={(v, n) => [v, n === 'visitors' ? 'Visiteurs' : 'Visites']} />
              <Bar dataKey="visitors" fill="#d946ef" radius={[4, 4, 0, 0]} />
              <Bar dataKey="visits" fill="#22d3ee" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
      <p className="text-xs text-muted-foreground">
        Visiteur = un navigateur différent (compté une fois par période). Visite = une session de navigation. Comptage anonyme, sans adresse IP ; vos propres visites admin et les robots sont exclus. Les compteurs du jour, du mois et de l'année repartent à zéro au changement de période (minuit, 1er du mois, 1er janvier).
      </p>
    </div>
  );
};
