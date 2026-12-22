import { useEffect, useRef, useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { FileText, Upload, Trash2, Download, Loader2 } from 'lucide-react';
import { Button } from './ui/button';
import { Label } from './ui/label';

const API = process.env.REACT_APP_BACKEND_URL;
const MAX = 5 * 1024 * 1024;
const ACCEPT = '.pdf,.doc,.docx,.jpg,.jpeg,.png';

// Build 324y — fiche technique d'un projet (groupe, Solo, DJ…), 5 Mo max
export const TechSheetField = ({ bandId }) => {
  const [state, setState] = useState({ loading: true, sheet: null, missing: false });
  const [busy, setBusy] = useState(false);
  const input = useRef(null);
  const headers = { Authorization: `Bearer ${localStorage.getItem('token')}` };
  const url = `${API}/api/tech-sheets/band/${encodeURIComponent(bandId || '')}`;

  useEffect(() => {
    if (!bandId) { setState({ loading: false, sheet: null, missing: true }); return; }
    axios.get(url, { headers })
      .then((r) => setState({ loading: false, sheet: r.data.tech_sheet, missing: false }))
      .catch((e) => setState({ loading: false, sheet: null, missing: e?.response?.status === 404, denied: e?.response?.status === 403 }));
  }, [bandId]); // eslint-disable-line react-hooks/exhaustive-deps

  const upload = async (file) => {
    if (!file) return;
    if (file.size > MAX) { toast.error('Fichier trop lourd : 5 Mo maximum'); return; }
    const fd = new FormData();
    fd.append('file', file);
    setBusy(true);
    try {
      const r = await axios.post(url, fd, { headers });
      setState({ loading: false, sheet: r.data.tech_sheet, missing: false });
      toast.success('Fiche technique enregistrée');
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Échec de l'envoi du fichier");
    } finally { setBusy(false); if (input.current) input.current.value = ''; }
  };
  const remove = async () => {
    if (!window.confirm('Supprimer la fiche technique de ce projet ?')) return;
    setBusy(true);
    try { await axios.delete(url, { headers }); setState({ loading: false, sheet: null, missing: false }); toast.success('Fiche technique supprimée'); }
    catch { toast.error('Suppression impossible'); } finally { setBusy(false); }
  };
  const download = async () => {
    try {
      const r = await axios.get(`${url}/file`, { headers, responseType: 'blob' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(r.data);
      a.download = state.sheet.filename;
      a.click();
    } catch { toast.error('Téléchargement impossible'); }
  };

  if (state.denied) return null;
  return (
    <div className="space-y-2 rounded-xl border border-white/10 p-4" data-testid="tech-sheet-field">
      <Label className="flex items-center gap-2"><FileText className="w-4 h-4 text-primary" /> Fiche technique (PDF, Word, JPG ou PNG · 5 Mo max)</Label>
      <p className="text-xs text-muted-foreground">Elle reste privée : elle n'est envoyée à un établissement que s'il la demande pour un événement validé, et seulement après votre accord par email.</p>
      {state.loading ? <Loader2 className="w-4 h-4 animate-spin" /> : state.missing ? (
        <p className="text-sm text-amber-300" data-testid="tech-sheet-save-first">Enregistrez d'abord le projet, puis rouvrez-le pour ajouter sa fiche technique.</p>
      ) : (
        <div className="flex flex-wrap items-center gap-2">
          {state.sheet && (
            <span className="text-sm truncate max-w-[16rem]" data-testid="tech-sheet-filename">📄 {state.sheet.filename} ({Math.ceil(state.sheet.size / 1024)} Ko)</span>
          )}
          <input ref={input} type="file" accept={ACCEPT} className="hidden" onChange={(e) => upload(e.target.files?.[0])} data-testid="tech-sheet-input" />
          <Button type="button" size="sm" variant="outline" className="rounded-full" disabled={busy} onClick={() => input.current?.click()} data-testid="tech-sheet-upload-btn">
            {busy ? <Loader2 className="w-4 h-4 mr-1 animate-spin" /> : <Upload className="w-4 h-4 mr-1" />}
            {state.sheet ? 'Remplacer' : 'Ajouter ma fiche technique'}
          </Button>
          {state.sheet && (
            <>
              <Button type="button" size="sm" variant="ghost" className="rounded-full" onClick={download} data-testid="tech-sheet-download-btn"><Download className="w-4 h-4" /></Button>
              <Button type="button" size="sm" variant="ghost" className="rounded-full text-red-400" disabled={busy} onClick={remove} data-testid="tech-sheet-delete-btn"><Trash2 className="w-4 h-4" /></Button>
            </>
          )}
        </div>
      )}
    </div>
  );
};
