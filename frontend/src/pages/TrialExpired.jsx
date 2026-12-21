import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import axios from "axios";
import { Button } from "../components/ui/button";
import { Clock, CreditCard, CheckCircle2, Music, Loader2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { toast } from "sonner";
import { handleCheckoutError } from "../utils/apiError";
import { useCgvConsent } from '../components/CgvConsent';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function TrialExpired() {
  const { token, user } = useAuth();
  const { askConsent, consentDialog } = useCgvConsent(token);
  const [loading, setLoading] = useState(false);
  const [yearlyDays, setYearlyDays] = useState(0);
  const cancelled = user?.subscription_status === "cancelled";
  useEffect(() => {
    if (!token) return;
    axios.get(`${API}/payments/trial-eligibility`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => setYearlyDays(r.data.eligible ? r.data.trial_days?.yearly || 0 : 0)).catch(() => {});
  }, [token]);

  const handleSubscribe = async (cycle = "monthly") => {
    setLoading(cycle);
    try {
      const originUrl = window.location.origin;
      const response = await axios.post(
        `${API}/payments/checkout`,
        { origin_url: originUrl, billing_cycle: cycle },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      // Redirect to Stripe Checkout
      window.location.href = response.data.url;
    } catch (error) {
      console.error("Error creating checkout:", error);
      handleCheckoutError(error, toast.error, "Erreur lors de la création de la session de paiement");
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-4">
      {consentDialog}
      <div className="max-w-2xl w-full">
        <div className="glassmorphism rounded-3xl p-8 md:p-12 text-center">
          {/* Icon */}
          <div className="w-20 h-20 rounded-full bg-primary/20 mx-auto flex items-center justify-center mb-6">
            <Clock className="w-10 h-10 text-primary" />
          </div>

          {/* Title — Build 212 (sync mobile) : durée d'essai Établissement Stripe = 6 mois pour les 200 premiers, sinon 3 mois. */}
          <h1 className="font-heading font-bold text-4xl md:text-5xl mb-4 text-gradient" data-testid="suspended-title">
            {cancelled ? "Votre abonnement est arrêté" : "Ton essai gratuit est terminé 🎉"}
          </h1>
          <p className="text-sm text-muted-foreground mb-4" data-testid="suspended-info">
            Votre établissement n'est plus visible sur la carte. Vos données sont conservées et tout revient dès votre abonnement.
          </p>

          {/* Message */}
          <p className="text-xl text-muted-foreground mb-8">
            Pour continuer sur Jam Connexion, choisis un abonnement mensuel à 9,99€/mois (sans engagement).
          </p>

          {/* Features reminder */}
          <div className="bg-background/50 rounded-2xl p-6 mb-8 text-left">
            <h3 className="font-heading font-semibold text-xl mb-4 text-center">
              Continuez à profiter de :
            </h3>
            <ul className="space-y-3">
              <li className="flex items-start gap-3">
                <CheckCircle2 className="w-5 h-5 text-secondary mt-0.5 flex-shrink-0" />
                <span>Créer et gérer vos événements musicaux</span>
              </li>
              <li className="flex items-start gap-3">
                <CheckCircle2 className="w-5 h-5 text-secondary mt-0.5 flex-shrink-0" />
                <span>Recevoir des candidatures de musiciens</span>
              </li>
              <li className="flex items-start gap-3">
                <CheckCircle2 className="w-5 h-5 text-secondary mt-0.5 flex-shrink-0" />
                <span>Être visible dans le répertoire des établissements</span>
              </li>
              <li className="flex items-start gap-3">
                <CheckCircle2 className="w-5 h-5 text-secondary mt-0.5 flex-shrink-0" />
                <span>Messagerie avec les musiciens</span>
              </li>
            </ul>
          </div>

          {/* Pricing */}
          <div className="glassmorphism rounded-2xl p-6 mb-8 neon-border">
            <div className="flex items-baseline justify-center gap-2 mb-2">
              <span className="font-heading font-bold text-5xl text-gradient">9,99€</span>
              <span className="text-muted-foreground text-lg">/mois</span>
            </div>
            <p className="text-sm text-muted-foreground">
              Sans engagement • Annulation à tout moment
            </p>
          </div>

          {/* CTA Button - Unique, pas d'échappatoire */}
          <div className="flex flex-col items-center gap-3">
            <Button
              data-testid="suspended-subscribe-monthly-btn"
              onClick={() => askConsent("venue", () => handleSubscribe("monthly"))}
              disabled={!!loading}
              size="lg"
              className="bg-primary hover:bg-primary/90 rounded-full text-lg px-12 py-7 font-heading font-semibold hover:shadow-[0_0_30px_rgba(217,70,239,0.6)] transition-all"
            >
              {loading === "monthly" ? (
                <>
                  <Loader2 className="w-6 h-6 mr-2 animate-spin" />
                  Chargement...
                </>
              ) : (
                <>
                  <CreditCard className="w-6 h-6 mr-2" />
                  Continuer avec l'abonnement
                </>
              )}
            </Button>
            <Button
              data-testid="suspended-subscribe-yearly-btn"
              variant="outline"
              onClick={() => askConsent("venue", () => handleSubscribe("yearly"))}
              disabled={!!loading}
              className="rounded-full"
            >
              {loading === "yearly" ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : null}
              Annuel 99,99 €/an{yearlyDays > 0 ? ` — ${yearlyDays} jours offerts` : ""}
            </Button>
          </div>

          {/* Support */}
          <p className="text-sm text-muted-foreground mt-8">
            Questions ? Contactez-nous à{" "}
            <a href="mailto:contactjamconnexion@gmail.com" className="text-primary hover:underline">
              contactjamconnexion@gmail.com
            </a>
          </p>
        </div>
      </div>
    </div>
  );
}
