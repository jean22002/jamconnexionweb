import axios from "axios";
import { Bell, Check, Trash2, X } from "lucide-react";
import { toast } from "sonner";
import { Button } from "./ui/button";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const isRead = (n) => n.read === true || n.is_read === true;

// Build 279 — liste de notifications commune : toucher = lu (+ lien), croix = supprimer, boutons tout lire / tout effacer
export const NotificationsList = ({ notifications, token, onChanged, onNavigate }) => {
  const headers = { headers: { Authorization: `Bearer ${token}` } };
  const run = async (fn, ok) => {
    try {
      await fn();
      if (ok) toast.success(ok);
    } catch (e) {
      toast.error("Action impossible, réessayez");
    } finally {
      onChanged?.();
      window.dispatchEvent(new CustomEvent("refresh-notifications"));
    }
  };
  const open = (n) => run(async () => {
    if (!isRead(n)) await axios.put(`${API}/notifications/${n.id}/read`, {}, headers);
    const target = n.link || n.data?.link;
    if (target && onNavigate) onNavigate(target.startsWith("/") ? target : `/${target}`);
  });

  if (!notifications?.length) {
    return (
      <div className="text-center py-8 text-muted-foreground" data-testid="notifications-empty">
        <Bell className="w-12 h-12 mx-auto mb-4 opacity-50" />
        <p>Aucune notification</p>
      </div>
    );
  }
  return (
    <div className="space-y-3" data-testid="notifications-list">
      <div className="flex justify-between items-center gap-2 mb-3">
        <Button variant="outline" size="sm" className="gap-1.5" data-testid="notifications-read-all"
          onClick={() => run(() => axios.put(`${API}/notifications/read-all`, {}, headers), "Toutes les notifications sont lues")}>
          <Check className="w-4 h-4" /> Tout marquer comme lu
        </Button>
        <Button variant="outline" size="sm" className="gap-1.5 text-red-400" data-testid="notifications-delete-all"
          onClick={() => window.confirm("Effacer toutes les notifications ?") && run(() => axios.delete(`${API}/notifications`, headers), "Notifications effacées")}>
          <Trash2 className="w-4 h-4" /> Tout effacer
        </Button>
      </div>
      {notifications.map((n) => (
        <div key={n.id} role="button" tabIndex={0} onClick={() => open(n)} data-testid={`notification-item-${n.id}`}
          className={`group relative p-3 pr-10 rounded-lg border cursor-pointer transition-colors hover:bg-white/5 ${isRead(n) ? "bg-black/20 border-white/5" : "bg-primary/10 border-primary/30"}`}>
          {!isRead(n) && <span className="absolute left-1.5 top-1/2 -translate-y-1/2 w-1.5 h-1.5 rounded-full bg-primary" />}
          <p className="text-sm">{n.message || n.title}</p>
          <p className="text-xs text-muted-foreground mt-1">
            {new Date(n.created_at).toLocaleDateString("fr-FR", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" })}
          </p>
          <button type="button" aria-label="Supprimer la notification" data-testid={`notification-delete-${n.id}`}
            onClick={(e) => { e.stopPropagation(); run(() => axios.delete(`${API}/notifications/${n.id}`, headers)); }}
            className="absolute right-2 top-2 p-1.5 rounded-full text-muted-foreground hover:text-red-400 hover:bg-white/10">
            <X className="w-4 h-4" />
          </button>
        </div>
      ))}
    </div>
  );
};
