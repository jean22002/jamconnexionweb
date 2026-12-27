import { useCallback, useEffect, useState } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import { CheckCircle, Clock, Loader2, Mail, RotateCcw } from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const FILTERS = [['pending', 'En attente'], ['treated', 'Traités'], ['all', 'Tous']];
const TYPE_LABELS = { venue: 'Établissement', musician: 'Musicien', melomane: 'Mélomane' };
const fmt = (iso) => (iso ? new Date(iso).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' }) : '');

// Messages reçus via le formulaire de contact, avec statut traité / en attente
export const AdminContactMessagesTab = ({ onPendingChange }) => {
  const [filter, setFilter] = useState('pending');
  const [data, setData] = useState({ items: [], counts: { pending: 0, treated: 0 } });
  const [loading, setLoading] = useState(true);
  const headers = { Authorization: `Bearer ${localStorage.getItem('token')}` };

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const r = await axios.get(`${API}/admin/contact-messages`, { params: { status: filter }, headers });
      onPendingChange?.(r.data.counts?.pending || 0);
      setData(r.data);
    } catch {
      toast.error('Impossible de charger les messages');
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  const setStatus = async (id, status) => {
    try {
      await axios.patch(`${API}/admin/contact-messages/${id}`, { status }, { headers });
      toast.success(status === 'treated' ? 'Message marqué comme traité' : 'Message remis en attente');
      load();
    } catch {
      toast.error('Échec de la mise à jour');
    }
  };

  return (
    <Card data-testid="admin-contact-messages">
      <CardHeader>
        <CardTitle className="flex items-center gap-2"><Mail className="w-5 h-5 text-primary" /> Messages de contact</CardTitle>
        <CardDescription>Messages envoyés depuis le bouton « Contact ». Répondez par email puis marquez-les comme traités.</CardDescription>
        <div className="flex flex-wrap gap-2 pt-3">
          {FILTERS.map(([value, label]) => (
            <Button key={value} size="sm" variant={filter === value ? 'default' : 'outline'} className="rounded-full" onClick={() => setFilter(value)} data-testid={`contact-filter-${value}`}>
              {label}{value !== 'all' && ` (${data.counts[value] ?? 0})`}
            </Button>
          ))}
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {loading ? (
          <div className="flex justify-center py-8"><Loader2 className="w-8 h-8 animate-spin text-primary" /></div>
        ) : data.items.length === 0 ? (
          <p className="text-center py-8 text-muted-foreground" data-testid="contact-messages-empty">Aucun message</p>
        ) : data.items.map((m) => <MessageRow key={m.id} m={m} onStatus={setStatus} />)}
      </CardContent>
    </Card>
  );
};

const MessageRow = ({ m, onStatus }) => {
  const treated = m.status === 'treated';
  return (
    <div className={`rounded-xl border p-4 space-y-2 ${treated ? 'border-white/10 opacity-70' : 'border-amber-400/40 bg-amber-400/5'}`} data-testid={`contact-message-${m.id}`}>
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant="outline" className={treated ? 'border-green-500/40 text-green-400' : 'border-amber-400/40 text-amber-300'} data-testid={`contact-message-status-${m.id}`}>
          {treated ? <><CheckCircle className="w-3 h-3 mr-1" />Traité</> : <><Clock className="w-3 h-3 mr-1" />En attente</>}
        </Badge>
        <span className="font-semibold">{m.subject_label}</span>
        <span className="text-xs text-muted-foreground ml-auto">{fmt(m.created_at)}</span>
      </div>
      <p className="text-sm">
        <strong>{m.name}</strong> · <a href={`mailto:${m.email}?subject=${encodeURIComponent(`Re: ${m.subject_label}`)}`} className="text-primary hover:underline" data-testid={`contact-message-reply-${m.id}`}>{m.email}</a>
        {m.profile_name && <> · Profil : {m.profile_name}{m.profile_type && ` (${TYPE_LABELS[m.profile_type] || m.profile_type} inscrit)`}</>}
      </p>
      <p className="text-sm text-muted-foreground whitespace-pre-wrap">{m.message}</p>
      <div className="flex items-center gap-2 pt-1">
        {treated ? (
          <>
            <span className="text-xs text-muted-foreground">Traité le {fmt(m.treated_at)}</span>
            <Button size="sm" variant="outline" className="rounded-full ml-auto" onClick={() => onStatus(m.id, 'pending')} data-testid={`contact-message-reopen-${m.id}`}>
              <RotateCcw className="w-4 h-4 mr-1" />Remettre en attente
            </Button>
          </>
        ) : (
          <Button size="sm" className="rounded-full ml-auto" onClick={() => onStatus(m.id, 'treated')} data-testid={`contact-message-treat-${m.id}`}>
            <CheckCircle className="w-4 h-4 mr-1" />Marquer comme traité
          </Button>
        )}
      </div>
    </div>
  );
};
