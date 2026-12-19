import { useState, useEffect, useRef } from "react";
import axios from "axios";
import { Switch } from "./ui/switch";
import { Label } from "./ui/label";
import { Bell, Loader2, Check, AlertCircle } from "lucide-react";
import { toast } from "sonner";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const TYPES = {
  venue: [
    ["new_participants", "Nouveaux participants", "Lorsqu'un utilisateur marque sa participation à un de vos événements"],
    ["new_applications", "Candidatures reçues", "Lorsqu'un musicien postule à un de vos événements"],
    ["application_cancellation", "Annulation de candidature", "Lorsqu'un musicien annule sa candidature"],
    ["new_messages", "Messages", "Lorsque vous recevez un nouveau message"],
    ["new_followers", "Nouveaux abonnés", "Lorsqu'un utilisateur suit votre établissement"],
  ],
  musician: [
    ["new_messages", "Messages", "Lorsque vous recevez un nouveau message"],
    ["friend_requests", "Demandes d'amis", "Nouvelles demandes d'amis et demandes acceptées"],
    ["application_response", "Réponses à mes candidatures", "Candidature acceptée, refusée ou annulée par l'établissement"],
    ["upcoming_events", "Rappels de concerts", "Rappels de vos concerts et événements à venir"],
    ["new_event_match", "Nouvelles scènes près de chez moi", "Bœufs, concerts et alertes « Trouver une scène » correspondant à vos critères"],
    ["plateaus", "Plateaux", "Invitations, réponses et demandes liées à vos plateaux"],
    ["badges_unlocked", "Badges", "Lorsque vous débloquez un nouveau badge"],
    ["subscription_expiring", "Abonnement PRO", "Fin de votre essai gratuit ou de votre abonnement"],
  ],
  melomane: [
    ["new_messages", "Messages", "Lorsque vous recevez un nouveau message"],
    ["friend_requests", "Demandes d'amis", "Nouvelles demandes d'amis et demandes acceptées"],
    ["upcoming_events", "Rappels d'événements", "Rappels des événements auxquels vous participez"],
    ["new_event_match", "Nouveaux événements près de chez moi", "Bœufs et concerts dans votre ville"],
  ],
};

export default function NotificationPreferences({ token, role = "venue" }) {
  const types = TYPES[role];
  const endpoint = `${API}/${role}s/me/notification-preferences`;
  const [preferences, setPreferences] = useState(Object.fromEntries(types.map(([k]) => [k, true])));
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const touched = useRef(false); // Build 320f — un clic prime sur un chargement plus lent

  useEffect(() => {
    fetchPreferences();
  }, []);

  const fetchPreferences = async () => {
    try {
      const response = await axios.get(endpoint, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (!touched.current) setPreferences({ ...Object.fromEntries(types.map(([k]) => [k, true])), ...response.data.notification_preferences });
    } catch (error) {
      console.error("Error fetching notification preferences:", error);
      toast.error("Erreur lors du chargement des préférences");
    } finally {
      setLoading(false);
    }
  };

  const handleToggle = async (key) => {
    touched.current = true;
    const newPreferences = {
      ...preferences,
      [key]: !preferences[key]
    };
    
    setPreferences(newPreferences);
    setSaving(true);

    try {
      await axios.put(
        endpoint,
        newPreferences,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      toast.success("Préférences enregistrées");
    } catch (error) {
      console.error("Error updating preferences:", error);
      toast.error("Erreur lors de la sauvegarde");
      // Revert on error
      setPreferences(preferences);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div className="glassmorphism rounded-2xl p-6">
        <div className="flex items-center justify-center py-8">
          <Loader2 className="w-6 h-6 animate-spin text-primary" />
        </div>
      </div>
    );
  }

  const notificationTypes = types.map(([key, label, description]) => ({ key, label, description }));

  return (
    <div className="glassmorphism rounded-2xl p-6" data-testid="notification-preferences">
      <div className="flex items-center gap-3 mb-6">
        <div className="w-10 h-10 bg-primary/20 rounded-full flex items-center justify-center">
          <Bell className="w-5 h-5 text-primary" />
        </div>
        <div>
          <h3 className="font-semibold text-lg">Préférences de notifications</h3>
          <p className="text-sm text-muted-foreground">
            Choisissez les notifications que vous souhaitez recevoir
          </p>
        </div>
      </div>

      <div className="space-y-4">
        {notificationTypes.map((type) => (
          <div
            key={type.key}
            className="flex items-start justify-between p-4 rounded-xl bg-white/5 hover:bg-white/10 transition"
          >
            <div className="flex-1 mr-4">
              <Label
                htmlFor={type.key}
                className="font-medium cursor-pointer"
              >
                {type.label}
              </Label>
              <p className="text-sm text-muted-foreground mt-1">
                {type.description}
              </p>
            </div>
            <div className="flex items-center gap-2">
              {saving && (
                <Loader2 className="w-4 h-4 animate-spin text-primary" />
              )}
              <Switch
                id={type.key}
                checked={preferences[type.key]}
                onCheckedChange={() => handleToggle(type.key)}
                disabled={saving}
                data-testid={`notif-pref-${type.key}`}
              />
            </div>
          </div>
        ))}
      </div>

      <div className="mt-6 p-4 bg-primary/10 border border-primary/30 rounded-xl flex items-start gap-3">
        <AlertCircle className="w-5 h-5 text-primary flex-shrink-0 mt-0.5" />
        <div className="text-sm">
          <p className="font-medium text-primary mb-1">À propos des notifications</p>
          <p className="text-muted-foreground">
            Une notification désactivée ne vous est plus envoyée sur votre téléphone ni dans votre navigateur.
            Ces choix sont les mêmes sur le site et dans l'application.
          </p>
        </div>
      </div>
    </div>
  );
}
