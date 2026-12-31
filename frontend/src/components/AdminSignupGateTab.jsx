import { useEffect, useState } from 'react';
import axios from 'axios';
import { WaitlistEmails } from './WaitlistEmails';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Switch } from './ui/switch';

const API = process.env.REACT_APP_BACKEND_URL;
const ROLES = [['venue', 'Établissements'], ['musician', 'Musiciens / artistes'], ['melomane', 'Mélomanes']];

export const AdminSignupGateTab = ({ token }) => {
  const headers = { Authorization: `Bearer ${token}` };
  const [open, setOpen] = useState(null);
  const [waitlist, setWaitlist] = useState({});

  useEffect(() => {
    axios.get(`${API}/api/admin/signup-settings`, { headers }).then((r) => setOpen(r.data.open)).catch(() => toast.error('Chargement impossible'));
    axios.get(`${API}/api/admin/waitlist`, { headers }).then((r) => setWaitlist(r.data)).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const toggle = async (role, value) => {
    const next = { ...open, [role]: value };
    setOpen(next);
    try {
      await axios.put(`${API}/api/admin/signup-settings`, next, { headers });
      toast.success(`Inscriptions ${ROLES.find(([r]) => r === role)[1].toLowerCase()} ${value ? 'ouvertes' : 'fermées'}`);
    } catch {
      setOpen(open);
      toast.error('Enregistrement impossible');
    }
  };

  return (
    <Card data-testid="admin-signup-gate">
      <CardHeader><CardTitle>Ouverture des inscriptions</CardTitle></CardHeader>
      <CardContent className="space-y-4">
        <p className="text-sm text-muted-foreground">Fermé : les nouvelles inscriptions sont refusées (site et app) et un message « ouverture dans quelques semaines » s'affiche. Les comptes existants se connectent normalement. En rouvrant un type de compte, sa liste d'attente reçoit automatiquement un email « les inscriptions sont ouvertes ».</p>
        {open && ROLES.map(([role, label]) => (
          <div key={role} className="flex items-start justify-between p-3 rounded-xl border border-white/10">
            <div>
              <p className="font-medium">{label}</p>
              <p className={`text-xs ${open[role] ? 'text-green-400' : 'text-red-400'}`} data-testid={`signup-gate-state-${role}`}>{open[role] ? 'Inscriptions ouvertes' : 'Inscriptions fermées'}</p>
              <p className="text-xs text-muted-foreground" data-testid={`waitlist-count-${role}`}>Liste d'attente : {waitlist[role]?.total ?? 0} inscrit(s) · {waitlist[role]?.pending ?? 0} à prévenir</p>
              <WaitlistEmails role={role} headers={headers} count={waitlist[role]?.total} />
            </div>
            <Switch checked={open[role]} onCheckedChange={(v) => toggle(role, v)} data-testid={`signup-gate-switch-${role}`} />
          </div>
        ))}
      </CardContent>
    </Card>
  );
};
