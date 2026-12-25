import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "../../../components/ui/button";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const hasAmount = (ev) => ev.payment_method === "promotion" || parseFloat(String(ev.amount ?? ev.payment ?? "").replace(",", ".")) > 0;

// Build 327d/f — « Marquer payé » sur la carte ; demande le montant s'il manque (repris par la comptabilité)
export const PaymentQuickButton = ({ event, kind }) => {
  const [status, setStatus] = useState(event.payment_status || "pending");
  const [amountKnown, setAmountKnown] = useState(hasAmount(event));
  const [asking, setAsking] = useState(false);
  const [amount, setAmount] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { setStatus(event.payment_status || "pending"); setAmountKnown(hasAmount(event)); }, [event]);
  if (status === "cancelled") return null;
  const paid = status === "paid";

  const send = async (next, value) => {
    setBusy(true);
    try {
      await axios.patch(`${API}/events/${kind}/${event.id}/payment-status`,
        { payment_status: next, ...(value !== undefined ? { amount: value } : {}) },
        { headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } });
      setStatus(next); setAsking(false);
      if (value !== undefined) setAmountKnown(true);
      toast.success(next === "paid" ? "Marqué payé — comptabilité mise à jour" : "Remis en « Paiement en attente »");
      window.dispatchEvent(new Event("venue-events-refresh"));
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Impossible de modifier le paiement");
    } finally { setBusy(false); }
  };

  const click = (e) => {
    e.stopPropagation();
    if (paid) return send("pending");
    if (!amountKnown) return setAsking(true);
    send("paid");
  };

  if (asking) {
    const v = parseFloat(String(amount).replace(",", "."));
    return (
      <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()} data-testid={`quick-pay-amount-box-${kind}-${event.id}`}>
        <input type="number" min="0" step="0.01" autoFocus value={amount} onChange={(e) => setAmount(e.target.value)}
          placeholder="Montant €" className="w-24 h-8 px-2 rounded-full bg-black/30 border border-amber-500/50 text-sm"
          data-testid={`quick-pay-amount-${kind}-${event.id}`} />
        <Button size="sm" disabled={busy || !(v > 0)} onClick={() => send("paid", v)} className="rounded-full h-8"
          data-testid={`quick-pay-amount-ok-${kind}-${event.id}`}>OK</Button>
        <Button size="sm" variant="ghost" onClick={() => setAsking(false)} className="rounded-full h-8 px-2"
          data-testid={`quick-pay-amount-cancel-${kind}-${event.id}`}>✕</Button>
      </div>
    );
  }

  return (
    <Button size="sm" variant="outline" disabled={busy} onClick={click}
      title={paid ? "Cliquez pour remettre en attente" : amountKnown ? "Marquer le paiement comme effectué" : "Indiquez le montant puis validez"}
      className={`rounded-full ${paid ? "border-emerald-500/50 text-emerald-300" : "border-amber-500/50 text-amber-200"}`}
      data-testid={`quick-pay-${kind}-${event.id}`}>
      {paid ? "✓ Payé" : "💶 Marquer payé"}
    </Button>
  );
};
