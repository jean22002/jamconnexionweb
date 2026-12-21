import { useState } from 'react';
import axios from 'axios';
import { Link } from 'react-router-dom';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from './ui/dialog';
import { Checkbox } from './ui/checkbox';
import { Button } from './ui/button';

const API = process.env.REACT_APP_BACKEND_URL;
const LABELS = { venue: "l'abonnement établissement", musician: "l'abonnement Musicien PRO" };

// Build 324m — case « J'accepte les CGV » obligatoire avant d'ouvrir le paiement
export const useCgvConsent = (token) => {
  const [pending, setPending] = useState(null);
  const [checked, setChecked] = useState(false);

  const askConsent = (kind, action) => { setChecked(false); setPending({ kind, action }); };

  const confirm = async () => {
    const { kind, action } = pending;
    setPending(null);
    axios.post(`${API}/api/payments/cgv-consent`, { kind }, { headers: { Authorization: `Bearer ${token}` } }).catch(() => {});
    action();
  };

  const consentDialog = (
    <Dialog open={!!pending} onOpenChange={(v) => !v && setPending(null)}>
      <DialogContent data-testid="cgv-consent-dialog">
        <DialogHeader>
          <DialogTitle>Avant de continuer</DialogTitle>
          <DialogDescription>Vous allez souscrire {pending ? LABELS[pending.kind] : ''}.</DialogDescription>
        </DialogHeader>
        <label className="flex items-start gap-3 text-sm cursor-pointer" htmlFor="cgv-consent-check">
          <Checkbox id="cgv-consent-check" checked={checked} onCheckedChange={(v) => setChecked(!!v)} data-testid="cgv-consent-checkbox" className="mt-0.5" />
          <span>
            J'ai lu et j'accepte les{' '}
            <Link to="/cgv" target="_blank" className="text-primary underline" data-testid="cgv-consent-link">Conditions Générales de Vente</Link>
            {' '}et les{' '}
            <Link to="/cgu" target="_blank" className="text-primary underline">Conditions Générales d'Utilisation</Link>.
          </span>
        </label>
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="outline" className="rounded-full" onClick={() => setPending(null)} data-testid="cgv-consent-cancel">Annuler</Button>
          <Button className="rounded-full" disabled={!checked} onClick={confirm} data-testid="cgv-consent-continue">Continuer vers le paiement</Button>
        </div>
      </DialogContent>
    </Dialog>
  );

  return { askConsent, consentDialog };
};
