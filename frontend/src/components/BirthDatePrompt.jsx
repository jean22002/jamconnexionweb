import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "./ui/dialog";
import { Button } from "./ui/button";
import { BirthDateField } from "./BirthDateField";
import { useAuth } from "../context/AuthContext";
import { useAgeInfo } from "../hooks/useAgeInfo";
import { apiErrorMessage } from "../utils/apiError";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const DISMISS_KEY = "jc_birthdate_prompt_dismissed";

// Build 302 — comptes existants sans date de naissance : fenêtre qu'on peut fermer
export const BirthDatePrompt = () => {
  const { token, user } = useAuth();
  const info = useAgeInfo();
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (info?.birth_date_missing && !sessionStorage.getItem(DISMISS_KEY)) setOpen(true);
  }, [info?.birth_date_missing]);

  useEffect(() => {
    const force = () => setOpen(true);
    window.addEventListener("jc:birthdate-required", force);
    return () => window.removeEventListener("jc:birthdate-required", force);
  }, []);

  if (!info?.birth_date_missing) return null;

  const close = () => { sessionStorage.setItem(DISMISS_KEY, "1"); setOpen(false); };
  const save = async () => {
    if (!value) return toast.error("Indiquez votre date de naissance");
    setSaving(true);
    try {
      await axios.patch(`${API}/${info.path}`, { birth_date: value }, { headers: { Authorization: `Bearer ${token}` } });
      toast.success("Date de naissance enregistrée");
      setOpen(false);
      window.dispatchEvent(new Event("jc:age-updated"));
    } catch (e) {
      toast.error(apiErrorMessage(e));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Dialog open={open} onOpenChange={(o) => (o ? setOpen(true) : close())}>
      <DialogContent className="glassmorphism border-white/10 max-w-md" data-testid="birthdate-prompt">
        <DialogHeader>
          <DialogTitle>Indiquez votre date de naissance</DialogTitle>
          <DialogDescription>
            Elle reste strictement confidentielle et n'apparaît jamais sur votre profil.
            {user?.role !== "melomane" && " Elle est nécessaire pour souscrire un abonnement (réservé aux majeurs)."}
          </DialogDescription>
        </DialogHeader>
        <BirthDateField value={value} onChange={setValue} isVenue={user?.role === "venue"} testId="birthdate-prompt-input" />
        <p className="text-xs text-muted-foreground">Une seule saisie : pour la corriger ensuite, contactez le support.</p>
        <div className="flex justify-end gap-2">
          <Button variant="ghost" onClick={close} data-testid="birthdate-prompt-later">Plus tard</Button>
          <Button onClick={save} disabled={saving} data-testid="birthdate-prompt-save">Enregistrer</Button>
        </div>
      </DialogContent>
    </Dialog>
  );
};
