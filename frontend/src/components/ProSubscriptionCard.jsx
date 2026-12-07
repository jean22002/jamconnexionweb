import React, { useState } from 'react';
import axios from 'axios';
import { Crown, Loader2, Sparkles, ChevronDown, ChevronUp, Search, Bell, Landmark, Mic, BadgeCheck, FileText, BarChart3, Filter, Ban } from 'lucide-react';
import { Button } from './ui/button';

const API = process.env.REACT_APP_BACKEND_URL;
const PAYMENT_LINKS = {
  monthly: "https://buy.stripe.com/6oU9AS3WB4d2dg09XjafS05",
  yearly: "https://buy.stripe.com/3cI9ASbp3eRG4JuglHafS09",
};
const CYCLES = {
  monthly: { label: "Mensuel", price: "4,99 €", per: "/mois", trial: "2 mois", note: "Sans engagement" },
  yearly: { label: "Annuel", price: "49,90 €", per: "/an", trial: "3 mois", note: "2 mois offerts sur l'année" },
};
const FEATURES = [
  { icon: Search, title: "🔎 Trouver une scène", text: "Tous les créneaux ouverts des établissements, filtrés par région, style et type d'artiste" },
  { icon: Bell, title: "Alerte nouvelle scène", text: "Une notification dès qu'une scène correspond à tes critères" },
  { icon: Landmark, title: "Filtre GUSO", text: "Repère en un coup d'œil les établissements qui paient au GUSO" },
  { icon: Mic, title: "Projet solo nommé", text: "Présente ton projet solo sous son vrai nom" },
  { icon: BadgeCheck, title: "Badge PRO", text: "Démarque-toi auprès des établissements" },
  { icon: FileText, title: "Comptabilité & factures", text: "Suis tes cachets et tes concerts payés" },
  { icon: BarChart3, title: "Statistiques détaillées", text: "Tes concerts, candidatures et revenus en un coup d'œil" },
  { icon: Filter, title: "Filtres avancés sur la carte", text: "Trouve les lieux qui cherchent des artistes" },
  { icon: Ban, title: "Zéro publicité", text: "Une expérience sans interruption" },
];

const ProSubscriptionCard = ({ token, currentTier, profile }) => {
  const [loading, setLoading] = useState(false);
  const [cycle, setCycle] = useState("monthly");
  const [isExpanded, setIsExpanded] = useState(() => JSON.parse(localStorage.getItem('proOfferExpanded') ?? 'true'));
  const c = CYCLES[cycle];

  const toggle = () => setIsExpanded((v) => { localStorage.setItem('proOfferExpanded', JSON.stringify(!v)); return !v; });

  const startTrial = async () => {
    setLoading(true);
    try {
      const r = await axios.post(`${API}/api/musicians/me/subscribe-pro`, { billing_cycle: cycle }, { headers: { Authorization: `Bearer ${token}` } });
      window.location.href = r.data.checkout_url;
    } catch {
      const user = JSON.parse(localStorage.getItem('user') || '{}');
      const params = new URLSearchParams({ client_reference_id: user.id || '', prefilled_email: user.email || '' });
      window.location.href = `${PAYMENT_LINKS[cycle]}?${params}`;
    }
  };

  if (currentTier === 'pro') return null;

  return (
    <div className="mb-6" data-testid="pro-offer">
      <div className="glassmorphism rounded-xl p-4 mb-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary to-cyan-500 flex items-center justify-center"><Crown className="w-5 h-5 text-white" /></div>
          <div>
            <h2 className="font-heading font-semibold text-lg">Offre PRO</h2>
            <p className="text-xs text-muted-foreground">{c.trial} d'essai gratuit puis {c.price}{c.per}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {!isExpanded && (
            <Button size="sm" className="rounded-full" onClick={startTrial} disabled={loading} data-testid="pro-offer-start-compact">Essai gratuit</Button>
          )}
          <Button onClick={toggle} variant="ghost" size="sm" className="rounded-full" aria-label="Afficher l'offre PRO" data-testid="pro-offer-toggle">
            {isExpanded ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
          </Button>
        </div>
      </div>

      {isExpanded && (
        <div className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-primary/20 via-cyan-500/10 to-transparent border-2 border-primary/40 p-6 sm:p-8">
          <Sparkles className="absolute top-4 right-4 w-8 h-8 text-primary animate-pulse" />
          <h2 className="text-2xl sm:text-3xl font-heading font-bold mb-1">Passe <span className="text-primary">Musicien PRO</span></h2>
          <p className="text-muted-foreground mb-6">Tout ce que tu débloques pour trouver plus de dates :</p>

          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 mb-8" data-testid="pro-offer-features">
            {FEATURES.map(({ icon: Icon, title, text }) => (
              <div key={title} className="flex items-start gap-3 p-3 rounded-xl bg-black/20 border border-white/5">
                <div className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0"><Icon className="w-4 h-4 text-primary" /></div>
                <div><p className="font-semibold text-sm">{title}</p><p className="text-xs text-muted-foreground">{text}</p></div>
              </div>
            ))}
          </div>

          <div className="max-w-md mx-auto text-center">
            <div className="inline-flex p-1 rounded-full bg-black/30 mb-4">
              {Object.entries(CYCLES).map(([k, v]) => (
                <button key={k} onClick={() => setCycle(k)} data-testid={`pro-offer-cycle-${k}`}
                  className={`px-5 py-2 rounded-full text-sm transition-colors ${cycle === k ? 'bg-primary text-primary-foreground' : 'text-muted-foreground'}`}>{v.label}</button>
              ))}
            </div>
            <p className="text-3xl font-bold" data-testid="pro-offer-trial">{c.trial} <span className="text-primary">GRATUITS</span></p>
            <p className="text-muted-foreground mb-5">puis <span className="text-foreground font-semibold">{c.price}</span>{c.per} · {c.note}</p>
            <Button onClick={startTrial} disabled={loading} data-testid="pro-offer-start"
              className="w-full bg-gradient-to-r from-primary to-cyan-500 hover:opacity-90 text-white font-semibold py-7 text-lg rounded-full transition-transform hover:scale-[1.02]">
              {loading ? <Loader2 className="w-5 h-5 animate-spin mr-2" /> : <Crown className="w-5 h-5 mr-2" />}
              Commencer l'essai gratuit
            </Button>
            <p className="text-xs text-muted-foreground mt-3">Carte demandée pour l'essai · aucun prélèvement avant {c.trial} · un rappel 7 jours avant · résiliable en 1 clic</p>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProSubscriptionCard;
