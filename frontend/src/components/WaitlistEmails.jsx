import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';

const API = process.env.REACT_APP_BACKEND_URL;

// Liste d'attente d'un type de compte : emails (aucun nom n'est demandé à l'inscription), copie et export CSV
export const WaitlistEmails = ({ role, headers, count }) => {
  const [rows, setRows] = useState(null);
  const toggle = async () => {
    if (rows) return setRows(null);
    try { setRows((await axios.get(`${API}/api/admin/waitlist/${role}`, { headers })).data); }
    catch { toast.error('Chargement impossible'); }
  };
  const pending = (rows || []).filter((r) => !r.notified_at && !r.registered);
  const copy = async () => {
    await navigator.clipboard.writeText(pending.map((r) => r.email).join(', '));
    toast.success(`${pending.length} email(s) copié(s)`);
  };
  const csv = () => {
    const lines = ['email,inscrit_le,prevenu_le,compte_cree', ...rows.map((r) => [r.email, r.created_at?.slice(0, 10) || '', r.notified_at?.slice(0, 10) || '', r.registered ? 'oui' : 'non'].join(','))];
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([lines.join('\n')], { type: 'text/csv' }));
    a.download = `liste-attente-${role}.csv`;
    a.click();
  };
  if (!count) return null;
  return (
    <div className="mt-2">
      <button type="button" onClick={toggle} className="text-xs text-secondary hover:underline" data-testid={`waitlist-toggle-${role}`}>
        {rows ? 'Masquer la liste' : 'Voir les emails'}
      </button>
      {rows && (
        <div className="mt-2 space-y-2" data-testid={`waitlist-list-${role}`}>
          <div className="flex gap-2">
            <button type="button" onClick={copy} disabled={!pending.length} className="px-3 py-1 rounded-full text-xs border border-white/20 hover:bg-white/10 disabled:opacity-40" data-testid={`waitlist-copy-${role}`}>Copier les {pending.length} à prévenir</button>
            <button type="button" onClick={csv} className="px-3 py-1 rounded-full text-xs border border-white/20 hover:bg-white/10" data-testid={`waitlist-csv-${role}`}>Exporter en CSV</button>
          </div>
          <ul className="max-h-64 overflow-y-auto divide-y divide-white/5 rounded-lg border border-white/10">
            {rows.map((r, i) => (
              <li key={r.email} className="flex items-center justify-between gap-2 px-3 py-1.5 text-xs" data-testid={`waitlist-row-${role}-${i}`}>
                <span className="truncate">{r.email}</span>
                <span className={`flex-shrink-0 ${r.registered ? 'text-green-400' : r.notified_at ? 'text-muted-foreground' : 'text-amber-400'}`}>
                  {r.registered ? 'Compte créé' : r.notified_at ? `Prévenu le ${new Date(r.notified_at).toLocaleDateString('fr-FR')}` : 'À prévenir'}
                  {' · '}{r.created_at ? new Date(r.created_at).toLocaleDateString('fr-FR') : ''}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};
