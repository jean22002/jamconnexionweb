import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { BellRing, Check, Loader2 } from 'lucide-react';
import { Input } from './ui/input';
import { Button } from './ui/button';

const API = process.env.REACT_APP_BACKEND_URL;
const ROLES = [['venue', 'Établissement'], ['musician', 'Musicien / artiste'], ['melomane', 'Mélomane']];

export const WaitlistForm = ({ defaultRole = 'musician' }) => {
  const [role, setRole] = useState(defaultRole);
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await axios.post(`${API}/api/waitlist`, { email: email.trim(), role });
      setDone(true);
    } catch (err) {
      toast.error(err?.response?.status === 422 ? 'Adresse email invalide' : 'Inscription impossible, réessayez plus tard');
    } finally {
      setBusy(false);
    }
  };

  if (done) {
    return (
      <p className="flex items-center gap-2 text-sm text-green-400" data-testid="waitlist-success">
        <Check className="w-4 h-4" />C'est noté ! Vous recevrez un email le jour de l'ouverture.
      </p>
    );
  }
  return (
    <form onSubmit={submit} className="space-y-3" data-testid="waitlist-form">
      <p className="flex items-center gap-2 text-sm font-medium"><BellRing className="w-4 h-4 text-primary" />Prévenez-moi le jour de l'ouverture</p>
      <div className="flex flex-wrap gap-2" role="group" aria-label="Type de compte">
        {ROLES.map(([r, label]) => (
          <button key={r} type="button" onClick={() => setRole(r)} aria-pressed={role === r} data-testid={`waitlist-role-${r}`}
            className={`px-3 py-1 rounded-full text-xs border transition-colors ${role === r ? 'bg-primary/20 border-primary text-white' : 'border-white/15 text-muted-foreground hover:text-white'}`}>
            {label}
          </button>
        ))}
      </div>
      <div className="flex gap-2">
        <Input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="votre@email.fr"
          className="h-10 bg-black/20 border-white/10" data-testid="waitlist-email" />
        <Button type="submit" disabled={busy || !email.trim()} className="rounded-full h-10" data-testid="waitlist-submit">
          {busy ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Me prévenir'}
        </Button>
      </div>
    </form>
  );
};
