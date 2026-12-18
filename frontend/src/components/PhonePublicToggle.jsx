import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Switch } from "./ui/switch";
import { Label } from "./ui/label";
import { useAuth } from "../context/AuthContext";
import { useAgeInfo } from "../hooks/useAgeInfo";
import { apiErrorMessage } from "../utils/apiError";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Build 302 — téléphone masqué par défaut ; visible des autres seulement si le majeur l'active
export const PhonePublicToggle = ({ path = "musicians/me" }) => {
  const { token } = useAuth();
  const ageInfo = useAgeInfo();
  const [on, setOn] = useState(false);
  const headers = { Authorization: `Bearer ${token}` };

  useEffect(() => {
    axios.get(`${API}/${path}`, { headers }).then((r) => setOn(!!r.data.phone_public)).catch(() => {});
  }, [path, token]); // eslint-disable-line react-hooks/exhaustive-deps

  const change = async (v) => {
    setOn(v);
    try {
      await axios.patch(`${API}/${path}`, { phone_public: v }, { headers });
      toast.success(v ? "Téléphone visible sur votre profil public" : "Téléphone masqué");
    } catch (e) {
      setOn(!v);
      toast.error(apiErrorMessage(e));
    }
  };

  const minor = ageInfo?.is_adult !== true;
  return (
    <div className="flex items-start justify-between gap-3 p-3 rounded-lg bg-black/10 border border-white/10" data-testid="phone-public-row">
      <div>
        <Label className="text-sm">Afficher mon téléphone sur mon profil public</Label>
        <p className="text-xs text-muted-foreground mt-1">
          {minor
            ? "Réservé aux personnes majeures ayant indiqué leur date de naissance. Votre téléphone reste privé."
            : "Désactivé par défaut. Votre email n'est jamais affiché."}
        </p>
      </div>
      <Switch checked={on} onCheckedChange={change} disabled={minor} data-testid="phone-public-switch" />
    </div>
  );
};
