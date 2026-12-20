import { useState, useEffect, useCallback } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "../ui/button";
import { Mic, Check, X, MapPin, Clock, FileText, Upload } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const STATUS = {
  pending: { label: "⏳ En attente de votre réponse", cls: "bg-amber-500/20 text-amber-300" },
  accepted: { label: "✅ Acceptée", cls: "bg-green-500/20 text-green-300" },
  declined: { label: "❌ Refusée", cls: "bg-red-500/20 text-red-300" },
};

const frDate = (d) => new Date(`${d}T12:00:00`).toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long", year: "numeric" });

// Build 320ze — propositions d'animation de bœuf reçues par le musicien (projet Solo animateur)
export const JamHostInvitations = () => {
  const [items, setItems] = useState([]);
  const [busy, setBusy] = useState(null);

  const load = useCallback(async () => {
    try {
      const res = await axios.get(`${API}/musicians/me/jam-invitations`, { headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } });
      setItems(res.data || []);
    } catch (e) {
      setItems([]);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const uploadInvoice = async (id, file) => {
    if (!file) return;
    setBusy(id);
    const fd = new FormData();
    fd.append("file", file);
    try {
      await axios.post(`${API}/${items.find((x) => x.id === id)?.kind || "jams"}/${id}/host-invoice`, fd, { headers: { Authorization: `Bearer ${localStorage.getItem("token")}`, "Content-Type": "multipart/form-data" } });
      toast.success("Facture envoyée à l'établissement 🧾");
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Erreur lors de l'envoi de la facture");
    } finally {
      setBusy(null);
    }
  };

  const answer = async (id, accept) => {
    setBusy(id);
    try {
      await axios.post(`${API}/${items.find((x) => x.id === id)?.kind || "jams"}/${id}/host-response`, { accept }, { headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } });
      toast.success(accept ? "Animation acceptée : le bœuf est ajouté à votre planning 🎤" : "Animation refusée, l'établissement est prévenu");
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Erreur, réessayez");
    } finally {
      setBusy(null);
    }
  };

  const answerSeries = async (it, accept) => {
    setBusy(it.series_id);
    try {
      const res = await axios.post(`${API}/host-series/${it.series_id}/response?kind=${it.kind}`, { accept }, { headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } });
      toast.success(accept ? `${res.data.updated} dates acceptées et ajoutées à votre planning 🎤` : `${res.data.updated} dates refusées`);
      load();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Erreur, réessayez");
    } finally {
      setBusy(null);
    }
  };

  const pendingInSeries = (sid) => items.filter((x) => x.series_id === sid && x.status === "pending").length;
  const firstOfSeries = (it) => it.series_id && items.find((x) => x.series_id === it.series_id && x.status === "pending")?.id === it.id;

  if (items.length === 0) return null;

  return (
    <div className="glassmorphism rounded-2xl p-6 mb-6 border border-amber-500/30" data-testid="jam-host-invitations">
      <h2 className="font-heading font-semibold text-xl mb-4 flex items-center gap-2"><Mic className="w-5 h-5 text-amber-400" /> Mes animations (bœufs, karaokés, spectacles)</h2>
      <div className="space-y-3">
        {items.map((it) => (
          <div key={it.id} className="p-4 rounded-xl bg-black/20 border border-white/10" data-testid={`jam-invitation-${it.id}`}>
            <div className="flex items-start justify-between gap-3 flex-wrap">
              <div>
                {firstOfSeries(it) && pendingInSeries(it.series_id) > 1 && (
                  <div className="flex flex-wrap items-center gap-2 mb-2 p-2 rounded-lg bg-primary/10 border border-primary/30" data-testid={`jam-series-${it.series_id}`}>
                    <span className="text-xs">📅 Série de {pendingInSeries(it.series_id)} dates en attente</span>
                    <Button size="sm" disabled={busy === it.series_id} onClick={() => answerSeries(it, true)} className="h-7 rounded-full bg-green-600 hover:bg-green-500" data-testid={`jam-series-accept-${it.series_id}`}>Tout accepter</Button>
                    <Button size="sm" variant="outline" disabled={busy === it.series_id} onClick={() => answerSeries(it, false)} className="h-7 rounded-full border-red-500/40 text-red-400" data-testid={`jam-series-decline-${it.series_id}`}>Tout refuser</Button>
                  </div>
                )}
                <p className="font-semibold"><span className="text-xs mr-2 px-2 py-0.5 rounded-full bg-white/10">{it.kind_label}</span>{it.title || it.kind_label} — {it.venue_name}</p>
                <p className="text-sm text-muted-foreground flex items-center gap-1 mt-1"><Clock className="w-3.5 h-3.5" /> {frDate(it.date)}{it.start_time ? ` • ${it.start_time}${it.end_time ? ` - ${it.end_time}` : ""}` : ""}</p>
                {(it.address || it.city) && <p className="text-sm text-muted-foreground flex items-center gap-1"><MapPin className="w-3.5 h-3.5" /> {[it.address, it.city].filter(Boolean).join(", ")}</p>}
              </div>
              <span className={`text-xs px-3 py-1 rounded-full ${STATUS[it.status]?.cls}`} data-testid={`jam-invitation-status-${it.id}`}>{STATUS[it.status]?.label}</span>
            </div>
            <div className="mt-3 p-3 rounded-lg bg-green-500/5 border border-green-500/20 text-sm" data-testid={`jam-invitation-conditions-${it.id}`}>
              💰 <strong>Conditions :</strong> {it.conditions}
              {it.has_pa_system && <span className="block mt-1">🔊 Sono sur place</span>}
              {it.instruments_available?.length > 0 && <span className="block mt-1">🎸 {it.instruments_available.join(", ")}</span>}
              {it.additional_info && <span className="block mt-1 text-muted-foreground">{it.additional_info}</span>}
            </div>
            {it.status === "accepted" && it.payment_method !== "promotion" && (
              <div className="flex items-center gap-3 mt-3 flex-wrap" data-testid={`jam-invitation-invoice-${it.id}`}>
                {it.host_invoice_file && (
                  <a href={it.host_invoice_file} target="_blank" rel="noreferrer" className="text-sm text-primary inline-flex items-center gap-1 underline" data-testid={`jam-invitation-invoice-link-${it.id}`}>
                    <FileText className="w-4 h-4" /> Facture envoyée
                  </a>
                )}
                <label className={`inline-flex items-center gap-1 px-3 py-1.5 rounded-full border border-white/15 text-sm cursor-pointer hover:bg-white/5 ${busy === it.id ? "opacity-50 pointer-events-none" : ""}`}>
                  <Upload className="w-4 h-4" /> {it.host_invoice_file ? "Remplacer la facture" : "Déposer ma facture"}
                  <input type="file" accept=".pdf,.jpg,.jpeg,.png,.webp" className="hidden" data-testid={`jam-invitation-invoice-input-${it.id}`}
                    onChange={(e) => { uploadInvoice(it.id, e.target.files?.[0]); e.target.value = ""; }} />
                </label>
                {it.payment_status && String(it.payment_status).toLowerCase().startsWith("pay") && <span className="text-xs text-green-400">💶 Paiement validé par l'établissement</span>}
              </div>
            )}
                        {it.status === "pending" && (
              <div className="flex gap-2 mt-3">
                <Button size="sm" disabled={busy === it.id} onClick={() => answer(it.id, true)} className="rounded-full gap-1 bg-green-600 hover:bg-green-500" data-testid={`jam-invitation-accept-${it.id}`}>
                  <Check className="w-4 h-4" /> Accepter
                </Button>
                <Button size="sm" variant="outline" disabled={busy === it.id} onClick={() => answer(it.id, false)} className="rounded-full gap-1 border-red-500/40 text-red-400" data-testid={`jam-invitation-decline-${it.id}`}>
                  <X className="w-4 h-4" /> Refuser
                </Button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};

export default JamHostInvitations;
