import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "../../../components/ui/button";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Build 327d — « Marquer payé » directement sur la carte (concert, bœuf, karaoké, spectacle)
export const PaymentQuickButton = ({ event, kind }) => {
  const [status, setStatus] = useState(event.payment_status || "pending");
  const [busy, setBusy] = useState(false);
  useEffect(() => setStatus(event.payment_status || "pending"), [event.payment_status]);
  if (status === "cancelled") return null;
  const paid = status === "paid";
  const change = async () => {
    const next = paid ? "pending" : "paid";
    setBusy(true);
    try {
      await axios.patch(`${API}/events/${kind}/${event.id}/payment-status`, { payment_status: next },
        { headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } });
      setStatus(next);
      toast.success(next === "paid" ? "Marqué payé" : "Remis en « Paiement en attente »");
      window.dispatchEvent(new Event("venue-events-refresh"));
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Impossible de modifier le paiement");
    } finally { setBusy(false); }
  };
  return (
    <Button size="sm" variant="outline" disabled={busy} onClick={(e) => { e.stopPropagation(); change(); }}
      title={paid ? "Cliquez pour remettre en attente" : "Marquer le paiement comme effectué"}
      className={`rounded-full ${paid ? "border-emerald-500/50 text-emerald-300" : "border-amber-500/50 text-amber-200"}`}
      data-testid={`quick-pay-${kind}-${event.id}`}>
      {paid ? "✓ Payé" : "💶 Marquer payé"}
    </Button>
  );
};
