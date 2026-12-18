import React, { useEffect, useState, useCallback } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Switch } from './ui/switch';
import { Loader2, Send, Download, AlertTriangle, CheckCircle } from 'lucide-react';

const API = process.env.REACT_APP_BACKEND_URL;
const eur = (milli) => `${(milli / 1000).toFixed(2).replace('.', ',')} €`;
const date = (ms) => (ms ? new Date(ms).toLocaleDateString('fr-FR') : '—');
const MODES = { off: 'Désactivé', sandbox: 'Test Apple (bac à sable)', production: 'Production' };
const CHANNELS = { api: 'API (iOS 26.4+)', manual: 'Manuel (iOS 26.2–26.3)', review: 'Version iOS à vérifier' };
const TOKEN_STATUS = { unused: 'Non utilisé', checkout_started: 'Paiement commencé', purchased: 'Acheté', no_purchase: 'Sans achat', unrecognized: 'Non reconnu' };
const STATES = { pending: 'En attente', sent: 'Déclaré', failed: 'Refusé', retry: 'Nouvel essai', uncertain: 'À vérifier' };

const Stat = ({ label, value, testid, warn }) => (
  <Card><CardContent className="pt-5">
    <p className="text-xs text-muted-foreground">{label}</p>
    <p className={`text-2xl font-bold ${warn ? 'text-red-400' : ''}`} data-testid={testid}>{value}</p>
  </CardContent></Card>
);

const TokensTable = ({ tokens, onChannel }) => (
  <Card><CardHeader><CardTitle className="text-base">Jetons iOS ({tokens.length})</CardTitle></CardHeader>
    <CardContent className="overflow-x-auto">
      <table className="w-full text-sm" data-testid="apple-tokens-table">
        <thead><tr className="text-left text-muted-foreground"><th>Créé</th><th>Type</th><th>iOS</th><th>Statut</th><th>Canal</th><th>Env.</th></tr></thead>
        <tbody>{tokens.map((t) => (
          <tr key={t.ref} className="border-t border-white/5" data-testid={`apple-token-${t.ref}`}>
            <td>{new Date(t.created_at).toLocaleDateString('fr-FR')}</td><td>{t.token_type}</td><td>{t.os_version || '—'}</td>
            <td>{TOKEN_STATUS[t.status] || t.status}</td>
            <td>{t.channel === 'review'
              ? <span className="flex gap-1">
                  <Button size="sm" variant="outline" onClick={() => onChannel(t.ref, 'api')} data-testid={`apple-token-api-${t.ref}`}>API</Button>
                  <Button size="sm" variant="outline" onClick={() => onChannel(t.ref, 'manual')} data-testid={`apple-token-manual-${t.ref}`}>Manuel</Button>
                </span>
              : CHANNELS[t.channel]}</td>
            <td>{t.sandbox ? <Badge variant="secondary">Test</Badge> : <Badge>Réel</Badge>}</td>
          </tr>))}</tbody>
      </table>
    </CardContent></Card>
);

const LinesTable = ({ lines }) => (
  <Card><CardHeader><CardTitle className="text-base">Transactions iOS ({lines.length})</CardTitle></CardHeader>
    <CardContent className="overflow-x-auto">
      <table className="w-full text-sm" data-testid="apple-lines-table">
        <thead><tr className="text-left text-muted-foreground"><th>Date</th><th>Événement</th><th>TTC</th><th>TVA</th><th>Jours payés</th><th>Commission</th><th>Statut</th></tr></thead>
        <tbody>{lines.map((l) => (
          <tr key={l.id} className="border-t border-white/5" data-testid={`apple-line-${l.id}`}>
            <td>{date(l.creation_ms)}</td><td>{l.kind === 'refund' ? (l.full_refund ? 'Remboursement total' : 'Remboursement partiel') : l.subscription_event}</td>
            <td>{eur(l.amount_incl_milli)}</td><td>{eur(l.tax_milli)}</td><td>{l.days_of_paid_service ?? '—'}</td>
            <td>{l.commissionable ? 'Oui' : 'Non'}</td><td>{l.sandbox ? 'Test · ' : ''}{l.status}</td>
          </tr>))}</tbody>
      </table>
    </CardContent></Card>
);

const ReportsTable = ({ reports, onRetry }) => (
  <Card><CardHeader><CardTitle className="text-base">Déclarations ({reports.length})</CardTitle></CardHeader>
    <CardContent className="overflow-x-auto">
      <table className="w-full text-sm" data-testid="apple-reports-table">
        <thead><tr className="text-left text-muted-foreground"><th>Créée</th><th>Type</th><th>Canal</th><th>État</th><th>Erreur</th><th /></tr></thead>
        <tbody>{reports.map((r) => (
          <tr key={r.request_id} className="border-t border-white/5" data-testid={`apple-report-${r.request_id}`}>
            <td>{new Date(r.created_at).toLocaleDateString('fr-FR')}</td><td>{r.status_sent}</td><td>{CHANNELS[r.channel]}</td>
            <td>{STATES[r.state] || r.state}</td><td className="max-w-xs truncate text-red-400">{r.error || ''}</td>
            <td>{r.state === 'failed' && <Button size="sm" variant="outline" onClick={() => onRetry(r.request_id)} data-testid={`apple-report-retry-${r.request_id}`}>Renvoyer</Button>}</td>
          </tr>))}</tbody>
      </table>
    </CardContent></Card>
);

export const AppleReportsTab = ({ token }) => {
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);
  const month = new Date().toISOString().slice(0, 7);
  const [exportMonth, setExportMonth] = useState(month);
  const headers = { Authorization: `Bearer ${token}` };

  const load = useCallback(async () => {
    try { setData((await axios.get(`${API}/api/admin/apple/overview`, { headers })).data); }
    catch { toast.error('Chargement des déclarations impossible'); }
  }, [token]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, [load]);

  const act = async (fn, ok) => {
    setBusy(true);
    try { const r = await fn(); toast.success(typeof ok === 'function' ? ok(r.data) : ok); await load(); }
    catch (e) { toast.error(e.response?.data?.detail?.message || 'Action impossible'); }
    setBusy(false);
  };
  const run = () => act(() => axios.post(`${API}/api/admin/apple/run`, {}, { headers }), (d) => d.note || `Déclarations : ${d.sent} envoyée(s), ${d.waiting} en attente`);
  const setSbp = (v) => act(() => axios.put(`${API}/api/admin/apple/commission`, { small_business: v }, { headers }), 'Taux de commission mis à jour');
  const setChannel = (ref, channel) => act(() => axios.put(`${API}/api/admin/apple/tokens/${ref}/channel`, { channel }, { headers }), 'Canal mis à jour');
  const retry = (id) => act(() => axios.post(`${API}/api/admin/apple/reports/${id}/retry`, {}, { headers }), 'Déclaration remise en attente');
  const markManual = () => act(() => axios.post(`${API}/api/admin/apple/manual/${exportMonth}/declared`, {}, { headers }), (d) => `${d.lines} transaction(s) marquée(s) déclarée(s)`);
  const download = async () => {
    try {
      const r = await axios.get(`${API}/api/admin/apple/manual/${exportMonth}.csv`, { headers, responseType: 'blob' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(r.data); a.download = `TD_JamConnexion_${exportMonth.slice(5)}${exportMonth.slice(0, 4)}.csv`; a.click();
    } catch { toast.error('Export impossible'); }
  };

  if (!data) return <div className="flex justify-center py-12"><Loader2 className="w-6 h-6 animate-spin" /></div>;
  const lastRun = data.runs[0];
  const failed = data.counts.reports.failed || 0;
  return (
    <div className="space-y-6" data-testid="apple-reports-tab">
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
        <Stat label="Mode" value={MODES[data.mode]} testid="apple-mode" />
        <Stat label="Clés Apple" value={data.keys_configured ? 'Configurées' : 'Absentes'} testid="apple-keys" warn={!data.keys_configured} />
        <Stat label="Déclarations refusées" value={failed} testid="apple-failed-count" warn={failed > 0} />
        <Stat label="Commission estimée (mois)" value={`${data.commission_month.estimated_eur.toFixed(2).replace('.', ',')} €`} testid="apple-commission-month" />
        <Stat label="Jetons chiffrés (nouvelle clé)" value={`${data.encryption.v2} / ${data.encryption.v1 + data.encryption.v2}`} testid="apple-encryption" />
      </div>

      <Card><CardContent className="pt-5 flex flex-wrap items-center gap-4">
        <Button onClick={run} disabled={busy} data-testid="apple-run-btn">{busy ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Send className="w-4 h-4 mr-2" />}Lancer les déclarations</Button>
        <label className="flex items-center gap-2 text-sm"><Switch checked={data.small_business} onCheckedChange={setSbp} data-testid="apple-sbp-switch" />Small Business Program (10 %)</label>
        <input type="month" value={exportMonth} onChange={(e) => setExportMonth(e.target.value)} className="bg-transparent border rounded px-2 py-1 text-sm" data-testid="apple-export-month" />
        <Button variant="outline" onClick={download} data-testid="apple-export-csv-btn"><Download className="w-4 h-4 mr-2" />Export manuel (iOS 26.2–26.3)</Button>
        <Button variant="outline" onClick={markManual} disabled={busy} data-testid="apple-manual-declared-btn">Marquer le mois comme déclaré</Button>
      </CardContent></Card>

      {lastRun && (
        <Card data-testid="apple-last-run"><CardContent className="pt-5 text-sm space-y-1">
          <p className="flex items-center gap-2">{lastRun.errors?.length ? <AlertTriangle className="w-4 h-4 text-amber-400" /> : <CheckCircle className="w-4 h-4 text-green-400" />}
            Dernier passage le {new Date(lastRun.at).toLocaleString('fr-FR')} : {lastRun.sent} envoyée(s), {lastRun.waiting} en attente, {lastRun.manual} manuelle(s), {lastRun.review} à vérifier</p>
          {lastRun.errors?.map((e) => <p key={e} className="text-amber-400">{e}</p>)}
        </CardContent></Card>
      )}
      <p className="text-xs text-muted-foreground" data-testid="apple-notifications-url">Adresse des notifications App Store Server (V2) : <code>{API}/api/apple/notifications</code> · {data.notifications.length} notification(s) reçue(s)</p>
      <p className="text-xs text-muted-foreground" data-testid="apple-commission-note">Commission estimée sur le montant hors TVA, 15 % (10 % avec le Small Business Program ou après un an d'abonnement), pour les achats faits dans les 7 jours après le clic. Estimation indicative : seule la facture Apple fait foi.</p>
      <TokensTable tokens={data.tokens} onChannel={setChannel} />
      <LinesTable lines={data.lines} />
      <ReportsTable reports={data.reports} onRetry={retry} />
    </div>
  );
};
