import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "../components/ui/button";
import { Check, ArrowLeft, Guitar, Mic, Loader2 } from "lucide-react";
import PromoCounter from "../components/PromoCounter";
import { PRO_FEATURES } from "../components/ProSubscriptionCard";
import { useAuth } from "../context/AuthContext";
import { useAgeInfo } from "../hooks/useAgeInfo";
import { handleCheckoutError } from "../utils/apiError";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

import { useCgvConsent } from '../components/CgvConsent';

export default function Tarifs() {
  const navigate = useNavigate();
  const [billingCycle, setBillingCycle] = useState("monthly"); // "monthly" | "yearly"
  const { user, token } = useAuth();
  const { askConsent, consentDialog } = useCgvConsent(token);
  const [promo, setPromo] = useState(null);
  const [checkoutLoading, setCheckoutLoading] = useState(null);
  const ageInfo = useAgeInfo();
  // Build 283 — un seul essai gratuit par personne
  const [trialEligible, setTrialEligible] = useState(true);
  const [signupTrial, setSignupTrial] = useState(null);
  useEffect(() => {
    if (!token) return;
    axios.get(`${process.env.REACT_APP_BACKEND_URL}/api/payments/trial-eligibility`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => { setTrialEligible(r.data.eligible !== false); if (r.data.signup_trial) setSignupTrial(r.data.trial_days || {}); }).catch(() => {});
  }, [token]);
  // Build 269 — un musicien ne voit que ses offres, un établissement la sienne, un visiteur tout
  const role = user?.role;
  const showMusician = !user || role !== "venue";
  const showVenue = !user || role !== "musician";
  const yearly = billingCycle === "yearly";

  useEffect(() => {
    axios.get(`${API}/stats/promo`).then((r) => setPromo(r.data)).catch(() => {});
  }, []);

  const startCheckout = async (kind) => {
    if (!user) return navigate(kind === "musician" ? "/musician-register" : "/venue-register");
    if (role !== kind) return toast.error(kind === "musician" ? "Offre réservée aux comptes musicien" : "Offre réservée aux comptes établissement");
    if (ageInfo?.is_adult === false) return toast.error("L'abonnement est réservé aux personnes majeures.");
    setCheckoutLoading(kind);
    try {
      const headers = { Authorization: `Bearer ${token}` };
      const r = kind === "musician"
        ? await axios.post(`${API}/musicians/me/subscribe-pro`, { billing_cycle: billingCycle }, { headers })
        : await axios.post(`${API}/payments/checkout`, { origin_url: window.location.origin, billing_cycle: billingCycle }, { headers });
      window.location.href = r.data.checkout_url || r.data.url;
    } catch (err) {
      handleCheckoutError(err, toast.error, "Le paiement n'a pas pu s'ouvrir. Réessayez dans un instant.");
      setCheckoutLoading(null);
    }
  };

  const signupTrialLeft = signupTrial ? (signupTrial[billingCycle] ?? 0) : null;
  const venueMonths = yearly ? promo?.current_offer_months_yearly : promo?.current_offer_months;

  const musicianFeatures = [
    "Carte interactive avec géolocalisation des établissements (accès illimité)",
    "Profils établissements détaillés (équipements, services, avis)",
    "Création de profil musicien & groupes (bio, styles, médias), membres invités par code",
    "Candidatures visibles en cliquant sur le profil des établissements : postulez seul ou avec votre groupe",
    "Musiciens dispo : trouvez un zicos, un remplaçant ou un groupe",
    "Recherche de musiciens et de groupes par région, département ou ville",
    "Annonces matos : vendez ou recherchez instruments, sono, lumière, pédales",
    "Plateaux : montez une soirée à plusieurs groupes",
    "Projet Solo : DJ, animateur de bœuf / karaoké ou artiste de spectacle",
    "Disponibilités partagées (au choix, par groupe ou projet) : les établissements voient vos dates libres sans aucun détail et vous envoient des propositions de prestation",
    "Fiche technique de projet (PDF, 5 Mo), envoyée seulement aux établissements dont vous acceptez la demande",
    "Rubrique privée « Informations administratives GUSO » (la transmission en un clic à l'établissement est incluse dans Musicien PRO)",
    "Messagerie interne : échangez avec les autres musiciens, et avec un établissement dès qu'il vous a contacté en premier, sans donner votre numéro ni votre email",
    "« Près de chez moi » et email du jeudi des sorties du week-end",
    "Amis et notifications en temps réel"
  ];

  const musicianProFeatures = [
    ...PRO_FEATURES.map((f) => `${f.title.replace("🔎 ", "")} — ${f.text}`),
    "Planning automatique — Chaque soirée acceptée (concert, DJ, bœuf, karaoké, spectacle, séries) s'ajoute avec son cachet",
  ];

  const venueFeatures = [
    "Profil établissement complet (photos, description, équipements)",
    "Géolocalisé sur la carte interactive : visibilité maximale",
    "Recherche de musiciens et de groupes par style, instrument, région, département ou ville",
    "Création de créneaux ouverts : musiciens et groupes candidatent, vous choisissez",
    "Concerts, bœufs, karaokés et spectacles — en date unique ou en série",
    "Recherche de DJ, animateurs de bœuf / karaoké et artistes de spectacle",
    "Confiez une soirée à un musicien inscrit : invitation, réponse et cachet suivis",
    "Alertes aux mélomanes proches + présence dans l'email du jeudi (sorties du week-end)",
    "Comptabilité des événements : cachets, statut de paiement, factures des artistes",
    "Planning visuel avec calendrier interactif",
    "Détail équipement & services (scène, sono, ingé son)",
    "Liens réseaux sociaux (Facebook, Instagram, YouTube)",
    "Jours de jam personnalisés et événements récurrents",
    "Réception et gestion des candidatures musiciens",
    "Messagerie interne : contactez directement musiciens et groupes",
    "Disponibilités des groupes : calendrier anonymisé sur 12 mois et proposition de prestation en quelques clics",
    "Demande de fiche technique d'un groupe ou projet, envoyée après accord de l'artiste",
    "Assistant GUSO : demandez aux musiciens leurs informations de déclaration et suivez qui les a transmises (la déclaration reste faite par vous sur guso.fr)",
    "Annuaire des musiciens PRO déclarables GUSO",
    "Festivals, associations et organisateurs d'événements : fiches Événement (lieu réel, dates, scènes), plusieurs appels par événement, sélection de plusieurs artistes et programmation publiée quand vous le décidez",
    "Système d'avis et notation par les musiciens",
    "Badge établissement vérifié pour plus de crédibilité",
    "Support prioritaire avec réponse rapide"
  ];

  return (
    <div className="min-h-screen bg-background">
      {consentDialog}
      {/* Header */}
      <header className="border-b border-border/40 backdrop-blur-sm sticky top-0 z-50 bg-background/80">
        <div className="container mx-auto px-4 h-16 flex items-center justify-between">
          <button
            onClick={() => navigate("/")}
            className="flex items-center gap-2 text-muted-foreground hover:text-foreground transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
            <span>Retour</span>
          </button>
          
          <div className="flex items-center gap-3">
            <img src="/logo-jamconnexion.png" alt="Jam Connexion" className="w-10 h-10 rounded-full object-cover" data-testid="brand-logo" />
            <h1 className="font-heading font-bold text-2xl text-gradient">Jam Connexion</h1>
          </div>

          {user ? <span className="w-20" /> : (
            <Button
              onClick={() => navigate("/auth")}
              variant="ghost"
              className="text-primary hover:text-primary/80"
              data-testid="tarifs-login-btn"
            >
              Connexion
            </Button>
          )}
        </div>
      </header>

      {/* Content */}
      <div className="container mx-auto px-4 py-16">
        <div className="text-center mb-10">
          <h1 className="font-heading font-bold text-4xl md:text-5xl mb-4 text-gradient">
            Choisissez votre formule
          </h1>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto mb-10">
            Que vous soyez musicien ou établissement, trouvez la solution qui vous correspond
          </p>

          {/* Build 95.9 — Toggle Mensuel / Annuel (économie de 2 mois en annuel) */}
          <div
            className="inline-flex items-center gap-1 p-1 rounded-full bg-black/30 border border-white/10"
            data-testid="billing-toggle"
          >
            <button
              onClick={() => setBillingCycle("monthly")}
              className={`px-6 py-2 rounded-full text-sm font-semibold transition-all ${
                billingCycle === "monthly"
                  ? "bg-primary text-white shadow-md"
                  : "text-muted-foreground hover:text-white"
              }`}
              data-testid="billing-monthly-btn"
            >
              Mensuel
            </button>
            <button
              onClick={() => setBillingCycle("yearly")}
              className={`px-6 py-2 rounded-full text-sm font-semibold transition-all flex items-center gap-2 ${
                billingCycle === "yearly"
                  ? "bg-primary text-white shadow-md"
                  : "text-muted-foreground hover:text-white"
              }`}
              data-testid="billing-yearly-btn"
            >
              Annuel
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-green-500/25 text-green-300 border border-green-500/40 font-bold uppercase tracking-wide">
                −2 mois
              </span>
            </button>
          </div>
          {billingCycle === "yearly" && (
            <p className="text-xs text-green-400 mt-3 font-medium" data-testid="billing-yearly-savings">
              🎉 Économisez jusqu&apos;à 19,89€ + <strong>1 mois d&apos;essai bonus</strong> sur les plans annuels
            </p>
          )}
        </div>

        {ageInfo?.is_adult === false && (
          <div className="max-w-xl mx-auto mb-8 p-6 rounded-2xl glassmorphism border border-white/10 text-center" data-testid="tarifs-minor-notice">
            <p className="font-semibold">Les abonnements sont réservés aux personnes majeures.</p>
            <p className="text-sm text-muted-foreground mt-2">Toutes les fonctionnalités gratuites de Jam Connexion restent accessibles avec votre compte.</p>
          </div>
        )}
        {/* Plans Grid */}
        <div className={`${ageInfo?.is_adult === false ? "hidden " : ""}grid gap-8 mx-auto items-start ${!user ? "md:grid-cols-2 lg:grid-cols-3 max-w-6xl" : showMusician && showVenue ? "md:grid-cols-2 max-w-4xl" : "md:grid-cols-1 max-w-xl"}`} data-testid="tarifs-plans-grid">
          
          {/* Plan Musicien gratuit — visiteurs uniquement */}
          {!user && (
          <div data-testid="tarifs-musician-free-card" className="glassmorphism rounded-3xl p-8 hover:shadow-[0_0_40px_rgba(217,70,239,0.3)] transition-all">
            <div className="flex items-center gap-4 mb-6">
              <div className="w-16 h-16 rounded-2xl bg-cyan-500/20 flex items-center justify-center">
                <Guitar className="w-8 h-8 text-cyan-400" />
              </div>
              <div>
                <h2 className="font-heading font-bold text-3xl">Musicien</h2>
                <p className="text-2xl font-bold text-cyan-400">Gratuit</p>
              </div>
            </div>

            <p className="text-muted-foreground mb-8">
              Accès complet à la plateforme pour trouver des spots et se connecter avec les établissements.
            </p>

            <ul className="space-y-4 mb-8">
              {musicianFeatures.map((feature, index) => (
                <li key={`musician-feat-${feature.slice(0, 20)}`} className="flex items-start gap-3">
                  <div className="mt-0.5 w-5 h-5 rounded-full bg-cyan-500/20 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3 h-3 text-cyan-400" />
                  </div>
                  <span className="text-foreground">{feature}</span>
                </li>
              ))}
            </ul>

            <Button
              onClick={() => navigate("/musician-register")}
              className="w-full bg-gradient-to-r from-cyan-500 to-cyan-400 hover:from-cyan-600 hover:to-cyan-500 text-white rounded-full py-4 h-auto min-h-[3.5rem] whitespace-normal leading-tight text-base xl:text-lg px-4 font-heading font-semibold"
              data-testid="tarifs-musician-free-btn"
            >
              Je suis un musicien
            </Button>
          </div>
          )}

          {/* Plan Musicien PRO — Build 95.8 */}
          {showMusician && (
          <div className="glassmorphism rounded-3xl p-8 hover:shadow-[0_0_40px_rgba(6,182,212,0.35)] transition-all border-2 border-cyan-500/40 relative" data-testid="tarifs-musician-pro-card">
            <div className="absolute -top-4 left-1/2 -translate-x-1/2 bg-gradient-to-r from-cyan-500 to-blue-500 px-5 py-1.5 rounded-full">
              <span className="font-heading font-semibold text-xs text-white">🎁 {yearly ? "3" : "2"} mois gratuits</span>
            </div>

            <div className="flex items-center gap-4 mb-6 mt-2">
              <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-cyan-500/30 to-blue-500/20 flex items-center justify-center">
                <Guitar className="w-8 h-8 text-cyan-300" />
              </div>
              <div>
                <h2 className="font-heading font-bold text-3xl">Musicien PRO</h2>
                {billingCycle === "monthly" ? (
                  <p className="text-2xl font-bold text-cyan-300" data-testid="musician-pro-price">
                    4,99€ <span className="text-base text-muted-foreground">/mois</span>
                  </p>
                ) : (
                  <div data-testid="musician-pro-price">
                    <p className="text-2xl font-bold text-cyan-300">
                      49,90€ <span className="text-base text-muted-foreground">/an</span>
                    </p>
                    <p className="text-xs text-muted-foreground line-through">
                      au lieu de 59,88€
                    </p>
                  </div>
                )}
                <p className="text-xs text-muted-foreground mt-1" data-testid="musician-pro-vat">TVA incluse</p>
              </div>
            </div>

            {/* Essai gratuit — Build 95.12 : 3 mois pour annuel (2 + 1 bonus) */}
            <div className="bg-cyan-500/10 border border-cyan-500/20 rounded-2xl p-4 mb-6">
              {billingCycle === "monthly" ? (
                <>
                  <p className="text-center text-cyan-300 font-semibold mb-1">
                    2 mois d&apos;essai gratuit
                  </p>
                  <p className="text-center text-xs text-muted-foreground">
                    Annulable à tout moment
                  </p>
                </>
              ) : (
                <>
                  <p className="text-center text-cyan-300 font-semibold mb-1">
                    🎁 3 mois d&apos;essai gratuits
                  </p>
                  <p className="text-center text-xs text-muted-foreground">
                    2 mois + 1 mois bonus annuel • Annulable à tout moment
                  </p>
                </>
              )}
            </div>

            <p className="text-muted-foreground mb-8">
              Boostez votre visibilité et trouvez plus de dates avec les outils PRO.
            </p>

            <ul className="space-y-3 mb-8">
              {musicianProFeatures.map((feature) => (
                <li
                  key={`musician-pro-${feature.slice(0, 25)}`}
                  className="flex items-start gap-3"
                >
                  <div className="mt-0.5 w-5 h-5 rounded-full bg-cyan-500/20 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3 h-3 text-cyan-300" />
                  </div>
                  <span className="text-foreground text-sm">{feature}</span>
                </li>
              ))}
            </ul>

            <Button
              onClick={() => (user && role === "musician" ? askConsent("musician", () => startCheckout("musician")) : startCheckout("musician"))}
              disabled={checkoutLoading === "musician"}
              className="w-full bg-gradient-to-r from-cyan-500 to-blue-500 hover:from-cyan-600 hover:to-blue-600 text-white rounded-full py-4 h-auto min-h-[3.5rem] whitespace-normal leading-tight text-base xl:text-lg px-4 font-heading font-semibold"
              data-testid="tarifs-musician-pro-btn"
            >
              {checkoutLoading === "musician" ? <Loader2 className="w-5 h-5 animate-spin" /> : !trialEligible ? "S'abonner à Musicien PRO" : billingCycle === "monthly"
                ? "Essayer 2 mois gratuitement"
                : "Essayer 3 mois gratuitement"}
            </Button>
            <p className="text-xs text-center text-muted-foreground mt-3">
              Aucun prélèvement pendant l&apos;essai
            </p>
          </div>
          )}

          {/* Plan Établissement */}
          {showVenue && (
          <div data-testid="tarifs-venue-card" className="glassmorphism rounded-3xl p-8 relative hover:shadow-[0_0_40px_rgba(217,70,239,0.4)] transition-all border-2 border-primary/40">
            {/* Badge Populaire */}
            <div className="absolute -top-4 right-8 bg-gradient-to-r from-primary to-secondary px-6 py-2 rounded-full">
              <span className="font-heading font-semibold text-sm">Populaire</span>
            </div>

            <div className="flex items-center gap-4 mb-6">
              <div className="w-16 h-16 flex-shrink-0 rounded-2xl bg-primary/20 flex items-center justify-center">
                <Mic className="w-8 h-8 text-primary" />
              </div>
              <div className="min-w-0">
                <h2 className="font-heading font-bold text-2xl lg:text-xl xl:text-2xl min-w-0">Établissement</h2>
                <p className="text-xs text-muted-foreground" data-testid="venue-plan-organizers">Bars, restaurants, salles, festivals, associations et organisateurs d'événements</p>
                {billingCycle === "monthly" ? (
                  <p className="text-2xl font-bold text-primary" data-testid="venue-price">
                    9,99€ <span className="text-base text-muted-foreground">/mois</span>
                  </p>
                ) : (
                  <div data-testid="venue-price">
                    <p className="text-2xl font-bold text-primary">
                      99,99€ <span className="text-base text-muted-foreground">/an</span>
                    </p>
                    <p className="text-xs text-muted-foreground line-through">
                      au lieu de 119,88€
                    </p>
                  </div>
                )}
                <p className="text-xs text-muted-foreground mt-1" data-testid="venue-vat">TVA incluse</p>
              </div>
            </div>

            {/* Essai gratuit — Build 269 : durée lue depuis /api/stats/promo */}
            <div className="bg-cyan-500/10 border border-cyan-500/20 rounded-2xl p-4 mb-6" data-testid="tarifs-venue-trial">
              <p className="text-center text-cyan-400 font-semibold mb-1">
                {venueMonths ? `🎁 ${venueMonths} mois d'essai gratuits` : "🎁 Essai gratuit"}
              </p>
              {promo && (
                <p className="text-center text-xs text-muted-foreground">
                  {promo.is_promo_available
                    ? `Offre de lancement pour les premiers établissements${yearly ? " • 1 mois bonus annuel" : ""}`
                    : `Annulable à tout moment${yearly ? " • 1 mois bonus annuel" : ""}`}
                </p>
              )}
            </div>

            <div className="mb-6" data-testid="tarifs-venue-spots">
              <PromoCounter variant="card" />
            </div>

            <p className="text-muted-foreground mb-8">
              Soyez visible sur la carte et attirez des musiciens talentueux dans votre établissement.
            </p>

            <ul className="space-y-4 mb-8">
              {venueFeatures.map((feature, index) => (
                <li key={`tarifs-feature-${index}`} className="flex items-start gap-3">
                  <div className="mt-0.5 w-5 h-5 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0">
                    <Check className="w-3 h-3 text-primary" />
                  </div>
                  <span className="text-foreground">{feature}</span>
                </li>
              ))}
            </ul>

            <Button
              onClick={() => (user && role === "venue" ? askConsent("venue", () => startCheckout("venue")) : startCheckout("venue"))}
              disabled={checkoutLoading === "venue"}
              data-testid="tarifs-venue-btn"
              className="w-full bg-primary hover:bg-primary/90 rounded-full py-4 h-auto min-h-[3.5rem] whitespace-normal leading-tight text-base xl:text-lg px-4 font-heading font-semibold hover:shadow-[0_0_30px_rgba(217,70,239,0.6)] transition-all"
            >
              {checkoutLoading === "venue" ? <Loader2 className="w-5 h-5 animate-spin" /> : role === "venue" ? (!trialEligible || signupTrialLeft === 0 ? "S'abonner" : signupTrialLeft ? `S'abonner (encore ${signupTrialLeft} jour${signupTrialLeft > 1 ? "s" : ""} gratuit${signupTrialLeft > 1 ? "s" : ""})` : venueMonths ? `Essayer ${venueMonths} mois gratuitement` : "Commencer l'essai gratuit") : "Je suis un établissement"}
            </Button>
          </div>
          )}

        </div>

        {/* Additional Info */}
        <div className="text-center mt-16 text-muted-foreground">
          <p>Questions ? Contactez-nous à{" "}
            <a href="mailto:contactjamconnexion@gmail.com" className="text-primary hover:underline">
              contactjamconnexion@gmail.com
            </a>
          </p>
        </div>
      </div>
    </div>
  );
}
