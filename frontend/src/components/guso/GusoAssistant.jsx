import { useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { ClipboardList, Loader2, Send, ExternalLink, Eye, BellRing, Plus, X, Printer, AlertCircle } from 'lucide-react';
import { Button } from '../ui/button';
import { Input } from '../ui/input';
import { Checkbox } from '../ui/checkbox';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '../ui/dialog';
import { gusoApi, authHeaders, errMsg, GUSO_STATUS_STYLE, frDay } from './GusoFields';

const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

const printRecap = (rec) => {
  const w = window.open('', '_blank', 'noopener=no');
  if (!w) return toast.error("Autorisez l'ouverture de fenêtres pour imprimer");
  const rows = rec.items.map((i) => `<section><h3>${esc(i.display_name)} ${i.band_name ? `— ${esc(i.band_name)}` : ''}</h3>
    ${i.fields ? `<table>${i.fields.map((f) => `<tr><th>${esc(f.label)}</th><td>${esc(f.value)}</td></tr>`).join('')}</table>` : `<p>${esc(i.status_label)}</p>`}</section>`).join('');
  w.document.write(`<html><head><title>Récapitulatif privé</title><style>body{font-family:sans-serif;padding:24px;color:#111}h1{font-size:20px}h3{margin:18px 0 6px}table{border-collapse:collapse;width:100%}th,td{border:1px solid #ccc;padding:6px;text-align:left;font-size:13px}th{width:40%;background:#f4f4f4}.d{font-size:12px;color:#555;border:1px solid #ddd;padding:8px;margin-top:20px}</style></head><body>
    <h1>Récapitulatif privé — ${esc(rec.venue_name)} — concert du ${frDay(rec.date)}</h1>${rows}<p class="d">${esc(rec.disclaimer)}</p></body></html>`);
  w.document.close(); w.focus(); w.print();
};

const DataDialog = ({ data, onClose }) => (
  <Dialog open onOpenChange={(o) => !o && onClose()}>
    <DialogContent className="glassmorphism border-white/10 max-w-md" data-testid="guso-data-dialog">
      <DialogHeader><DialogTitle>Informations GUSO — {data.display_name}</DialogTitle>
        <DialogDescription>Transmises le {new Date(data.transmitted_at).toLocaleDateString('fr-FR')} · accessibles jusqu'au {frDay(data.access_until)}</DialogDescription></DialogHeader>
      <dl className="space-y-1 text-sm">
        {data.fields.map((f) => (
          <div key={f.key} className="flex gap-3 border-b border-white/5 py-1"><dt className="w-2/5 text-muted-foreground">{f.label}</dt><dd className="flex-1 font-medium break-words" data-testid={`guso-data-${f.key}`}>{f.value}</dd></div>
        ))}
      </dl>
    </DialogContent>
  </Dialog>
);

const RequestRow = ({ r, act }) => (
  <div className="flex flex-wrap items-center gap-2 rounded-lg border border-white/10 p-3" data-testid={`guso-row-${r.id}`}>
    <div className="flex-1 min-w-[140px]">
      <p className="font-medium text-sm">{r.display_name}</p>
      <p className="text-xs text-muted-foreground">{[r.function, r.band_name].filter(Boolean).join(' · ') || '—'}</p>
    </div>
    <span className={`text-xs px-2 py-1 rounded-full ${GUSO_STATUS_STYLE[r.status]}`} data-testid={`guso-status-${r.id}`}>{r.status_label}</span>
    {r.can_view_data && <Button size="sm" variant="outline" className="rounded-full" onClick={() => act('view', r)} data-testid={`guso-view-${r.id}`}><Eye className="w-3 h-3 mr-1" />Consulter les informations GUSO</Button>}
    {r.status === 'transmitted' && <Button size="sm" variant="ghost" className="rounded-full text-orange-300" onClick={() => act('incomplete', r)} data-testid={`guso-incomplete-${r.id}`}><AlertCircle className="w-3 h-3 mr-1" />À compléter</Button>}
    {['pending', 'incomplete'].includes(r.status) && (
      <Button size="sm" variant="ghost" className="rounded-full" disabled={!r.can_remind} title={r.can_remind ? '' : 'Relance possible 24 h après le dernier envoi (3 maximum)'} onClick={() => act('remind', r)} data-testid={`guso-remind-${r.id}`}>
        <BellRing className="w-3 h-3 mr-1" />Relancer {r.reminders_count ? `(${r.reminders_count}/3)` : ''}
      </Button>
    )}
  </div>
);

const Selection = ({ d, picked, setPicked, externals, setExternals }) => {
  const [ext, setExt] = useState({ name: '', function: '' });
  const toggle = (id) => setPicked(picked.includes(id) ? picked.filter((x) => x !== id) : [...picked, id]);
  return (
    <div className="space-y-4" data-testid="guso-selection">
      <p className="text-sm text-muted-foreground">Cochez uniquement les musiciens qui joueront réellement et doivent être déclarés au GUSO.</p>
      {d.candidates.map((b) => (
        <div key={b.band_ref || b.band_name} className="space-y-2">
          <p className="text-sm font-semibold">{b.band_name}{b.is_solo ? ' · artiste solo' : ''}</p>
          {b.members.map((m) => (
            <label key={m.musician_id} className="flex items-center gap-3 rounded-lg border border-white/10 p-2 cursor-pointer text-sm">
              <Checkbox checked={picked.includes(m.musician_id)} onCheckedChange={() => toggle(m.musician_id)} data-testid={`guso-pick-${m.musician_id}`} />
              <span className="flex-1">{m.name}<span className="text-xs text-muted-foreground"> {m.instruments.join(', ')}</span></span>
              {!m.is_pro && <span className="text-[10px] text-cyan-300" title="Il pourra transmettre ses informations via Jam Connexion avec l'offre PRO">non PRO</span>}
            </label>
          ))}
        </div>
      ))}
      <div className="space-y-2">
        <p className="text-sm font-semibold">Artistes externes (non inscrits)</p>
        <p className="text-xs text-muted-foreground">Leurs informations seront récupérées en dehors de Jam Connexion. Aucun profil n'est créé.</p>
        {externals.map((e, i) => (
          <div key={`${e.name}-${i}`} className="flex items-center gap-2 text-sm" data-testid={`guso-external-${i}`}>
            <span className="flex-1">{e.name}{e.function ? ` · ${e.function}` : ''}</span>
            <Button size="icon" variant="ghost" onClick={() => setExternals(externals.filter((_, j) => j !== i))} aria-label="Retirer" data-testid={`guso-external-remove-${i}`}><X className="w-4 h-4" /></Button>
          </div>
        ))}
        <div className="flex gap-2">
          <Input placeholder="Nom" value={ext.name} maxLength={80} onChange={(e) => setExt({ ...ext, name: e.target.value })} className="bg-black/20 border-white/10" data-testid="guso-external-name" />
          <Input placeholder="Fonction" value={ext.function} maxLength={80} onChange={(e) => setExt({ ...ext, function: e.target.value })} className="bg-black/20 border-white/10" data-testid="guso-external-function" />
          <Button variant="outline" size="icon" disabled={ext.name.trim().length < 2} onClick={() => { setExternals([...externals, ext]); setExt({ name: '', function: '' }); }} aria-label="Ajouter" data-testid="guso-external-add"><Plus className="w-4 h-4" /></Button>
        </div>
      </div>
    </div>
  );
};

// Bouton + fenêtre « Assistant GUSO — Suivi administratif » dans la fiche d'un concert confirmé en mode GUSO
export const GusoAssistant = ({ concert }) => {
  const [open, setOpen] = useState(false);
  const [d, setD] = useState(null);
  const [picked, setPicked] = useState([]);
  const [externals, setExternals] = useState([]);
  const [busy, setBusy] = useState(false);
  const [data, setData] = useState(null);
  const isGuso = concert.is_guso || concert.payment_method === 'guso';
  if (!isGuso || concert.status === 'cancelled' || !(concert.bands || []).length) return null;

  const apply = (res) => {
    setD((cur) => ({ ...cur, ...res }));
    if (res.requests) {
      setPicked(res.requests.filter((r) => !r.external).map((r) => r.musician_id));
      setExternals(res.requests.filter((r) => r.external).map((r) => ({ name: r.display_name, function: r.function })));
    }
  };
  const load = async () => {
    setOpen(true);
    try { apply((await axios.get(gusoApi(`/concerts/${concert.id}`), { headers: authHeaders() })).data); }
    catch (e) { toast.error(errMsg(e, 'Assistant GUSO indisponible')); setOpen(false); }
  };
  const run = async (fn, okMsg) => {
    if (busy) return;
    setBusy(true);
    try { const res = await fn(); if (res?.data?.requests) apply(res.data); if (okMsg) toast.success(okMsg); }
    catch (e) { toast.error(errMsg(e, 'Action impossible')); } finally { setBusy(false); }
  };
  const save = () => axios.put(gusoApi(`/concerts/${concert.id}/selection`), { musician_ids: picked, externals }, { headers: authHeaders() });
  const send = () => run(() => axios.post(gusoApi(`/concerts/${concert.id}/send`), { musician_ids: picked, externals }, { headers: authHeaders() }), 'Demandes envoyées par email et notification');
  const act = (kind, r) => {
    if (kind === 'view') return run(async () => setData((await axios.get(gusoApi(`/requests/${r.id}/data`), { headers: authHeaders() })).data));
    if (kind === 'remind') return run(() => axios.post(gusoApi(`/requests/${r.id}/remind`), {}, { headers: authHeaders() }), 'Relance envoyée');
    const note = window.prompt('Que doit compléter ou corriger le musicien ?');
    if (note && note.trim().length >= 5) run(() => axios.post(gusoApi(`/requests/${r.id}/incomplete`), { note }, { headers: authHeaders() }), 'Le musicien est prévenu');
  };
  const recap = () => run(async () => printRecap((await axios.get(gusoApi(`/concerts/${concert.id}/recap`), { headers: authHeaders() })).data));
  const unsent = d ? picked.filter((id) => !d.requests.some((r) => r.musician_id === id && r.status !== 'not_sent')).length : 0;

  return (
    <>
      <Button size="sm" variant="outline" className="rounded-full w-full mt-2 border-emerald-500/40 text-emerald-300" onClick={load} data-testid={`guso-open-${concert.id}`}>
        <ClipboardList className="w-3 h-3 mr-1" />Préparer les déclarations GUSO
      </Button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="glassmorphism border-white/10 max-w-2xl max-h-[88vh] overflow-y-auto" data-testid="guso-assistant-dialog">
          <DialogHeader>
            <DialogTitle>Assistant GUSO — Suivi administratif</DialogTitle>
            <DialogDescription>{concert.title || 'Concert'} · {frDay(concert.date)}</DialogDescription>
          </DialogHeader>
          {!d ? <p className="text-muted-foreground">Chargement…</p> : (
            <div className="space-y-6">
              <Selection d={d} picked={picked} setPicked={setPicked} externals={externals} setExternals={setExternals} />
              <div className="flex flex-wrap gap-2">
                <Button onClick={send} disabled={busy || unsent === 0} className="rounded-full disabled:opacity-40" data-testid="guso-send">{busy ? <Loader2 className="w-4 h-4 mr-1 animate-spin" /> : <Send className="w-4 h-4 mr-1" />}Demander les informations GUSO{unsent ? ` (${unsent})` : ''}</Button>
                <Button variant="outline" onClick={() => run(save, 'Sélection enregistrée')} disabled={busy} className="rounded-full" data-testid="guso-save-selection">Enregistrer la sélection</Button>
              </div>
              {d.requests.length > 0 && (
                <div className="space-y-2">
                  <p className="text-sm font-semibold text-primary" data-testid="guso-progress">{d.progress.label}{d.progress.not_sent ? ` · ${d.progress.not_sent} demande(s) non envoyée(s)` : ''}{d.progress.external ? ` · ${d.progress.external} géré(s) hors Jam Connexion` : ''}</p>
                  {d.requests.map((r) => <RequestRow key={r.id} r={r} act={act} />)}
                </div>
              )}
              <div className="flex flex-wrap gap-2 border-t border-white/10 pt-4">
                <Button asChild variant="outline" className="rounded-full"><a href={d.guso_url} target="_blank" rel="noopener noreferrer" data-testid="guso-site-link"><ExternalLink className="w-4 h-4 mr-1" />Accéder au GUSO</a></Button>
                <Button variant="outline" className="rounded-full" onClick={recap} disabled={busy || !d.requests.some((r) => r.can_view_data || r.external)} data-testid="guso-recap"><Printer className="w-4 h-4 mr-1" />Récapitulatif privé</Button>
              </div>
              <p className="text-xs text-muted-foreground">Jam Connexion facilite uniquement la récupération des informations. Vous restez responsable de la préparation, de la vérification et de la transmission de vos déclarations GUSO ainsi que du paiement des cotisations.</p>
            </div>
          )}
        </DialogContent>
      </Dialog>
      {data && <DataDialog data={data} onClose={() => setData(null)} />}
    </>
  );
};
