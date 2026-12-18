import axios from "axios";
import { toast } from "sonner";
import { Trash2 } from "lucide-react";
import { Button } from "./ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogClose } from "./ui/dialog";
import { useAuth } from "../context/AuthContext";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const ConfirmAction = ({ icon: Icon, title, desc, items, button, confirm, danger, onConfirm, testid }) => (
  <div className={`flex items-start justify-between gap-4 p-4 rounded-lg border ${danger ? "bg-red-500/10 border-red-500/20" : "bg-white/5 border-white/10"}`}>
    <div>
      <p className="font-medium mb-1">{title}</p>
      <p className="text-xs text-muted-foreground">{desc}</p>
    </div>
    <Dialog>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm" className={`rounded-full ${danger ? "border-red-500/50 hover:bg-red-500/20" : ""}`} data-testid={`${testid}-btn`}>
          <Icon className="w-4 h-4 mr-2" />{button}
        </Button>
      </DialogTrigger>
      <DialogContent className="glassmorphism border-white/10">
        <DialogHeader><DialogTitle className={danger ? "text-red-400" : ""}>{title}</DialogTitle></DialogHeader>
        <ul className="text-sm space-y-2 text-muted-foreground p-4 bg-white/5 rounded-lg">
          {items.map((i) => <li key={i}>• {i}</li>)}
        </ul>
        <div className="flex gap-2 justify-end">
          <DialogClose asChild><Button variant="outline" className="rounded-full">Annuler</Button></DialogClose>
          <Button className={`rounded-full ${danger ? "bg-red-500 hover:bg-red-600" : ""}`} onClick={onConfirm} data-testid={`${testid}-confirm`}>{confirm}</Button>
        </div>
      </DialogContent>
    </Dialog>
  </div>
);

export const AccountManagement = () => {
  const { token, logout } = useAuth();
  const headers = { Authorization: `Bearer ${token}` };
  const run = async (call, ok) => {
    try {
      await call();
      toast.success(ok);
      setTimeout(() => logout(), 2000);
    } catch (e) {
      toast.error(e.response?.data?.detail?.message || e.response?.data?.detail || "Action impossible");
    }
  };
  return (
    <div className="space-y-3" data-testid="account-management">
      <h4 className="font-semibold text-red-400">Gestion du compte</h4>
      <ConfirmAction icon={Trash2} danger title="Supprimer mon compte" desc="Suppression définitive et irréversible de toutes vos données."
        items={["Toutes vos données seront supprimées", "Vos groupes, candidatures et concerts seront perdus", "Vos connexions seront effacées", "Cette action ne peut pas être annulée"]}
        button="Supprimer" confirm="Confirmer la suppression" testid="account-delete"
        onConfirm={() => run(() => axios.delete(`${API}/account/delete`, { headers }), "Compte supprimé définitivement")} />
    </div>
  );
};
