import { Link } from "react-router-dom";
import { ContactButton } from "../components/contact/ContactButton";
import { useState, useEffect } from "react";
import axios from "axios";
import { Button } from "../components/ui/button";
import { Music, MapPin, Users, Mic2, Guitar, Radio, ArrowRight, Check, Music2, ChevronDown, ChevronUp, User, Edit } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import SkeletonLoader, { StatsSkeleton } from "../components/SkeletonLoader";
import PromoCounter from "../components/PromoCounter";
import { PRO_FEATURES } from "../components/ProSubscriptionCard";
import { CommunityCounts } from "../components/CommunityCounts";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

import { LaunchCountdown } from '../components/LaunchCountdown';
import { JamSocialLinks } from '../components/JamSocialLinks';
import { useSignupStatus, SignupClosedDialog } from '../components/SignupClosed';
export default function Landing() {
  const { user } = useAuth();
  const [stats, setStats] = useState({ musicians: 0, venues: 0 });
  const signupStatus = useSignupStatus();
  const [closedDialog, setClosedDialog] = useState(false);
  // Build 324n — boutons d'inscription bloqués tant que le type de compte est fermé
  const guard = (roles) => (e) => {
    if (roles.every((r) => !signupStatus.isOpen(r))) { e.preventDefault(); setClosedDialog(true); }
  };
  const [showStats, setShowStats] = useState(false);
  const [loadingStats, setLoadingStats] = useState(true);
  const [openFAQ, setOpenFAQ] = useState(null);
  
  // Déterminer si l'utilisateur a déjà un statut PRO
  const isPro = user && (
    (user.role === 'musician' && user.tier === 'pro') ||
    (user.role === 'venue' && user.subscription_status === 'active')
  );

  // Build 320zk — après le 200e établissement : bandeau communauté
  const [promoOpen, setPromoOpen] = useState(null);
  useEffect(() => {
    axios.get(`${API}/stats/promo`).then((r) => setPromoOpen(r.data.is_promo_available !== false)).catch(() => setPromoOpen(true));
  }, []);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        // Utiliser un endpoint optimisé qui retourne juste les compteurs
        // Au lieu de charger toutes les données
        const response = await axios.get(`${API}/stats/counts`);
        
        if (response.data) {
          const { musicians: musiciansCount, venues: venuesCount } = response.data;
          setStats({ musicians: musiciansCount, venues: venuesCount });
          
          // Show stats only if at least one exceeds 100
          if (musiciansCount > 100 || venuesCount > 100) {
            setShowStats(true);
          }
        }
      } catch (error) {
        console.error("Error fetching stats:", error);
        // Fallback: Afficher des stats par défaut si l'endpoint n'existe pas encore
        setStats({ musicians: 0, venues: 0 });
      } finally {
        setLoadingStats(false);
      }
    };

    // Retarder légèrement le chargement des stats (non-critique)
    const timer = setTimeout(fetchStats, 500);
    return () => clearTimeout(timer);
  }, []);

  return (
    <div className="min-h-screen bg-background">
      <SignupClosedDialog open={closedDialog} onClose={() => setClosedDialog(false)} />
      {/* Navigation */}
      <nav className="fixed top-0 left-0 right-0 z-50 glassmorphism">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <Link to="/" className="flex items-center gap-2">
              <img src="/logo-jamconnexion.png" alt="Jam Connexion" className="w-10 h-10 rounded-full object-cover shrink-0 shadow-[0_0_12px_rgba(168,85,247,0.45)]" data-testid="brand-logo" />
              <span className="font-heading font-bold text-xl text-gradient">Jam Connexion</span>
            </Link>
            
            <div className="flex items-center gap-1 sm:gap-4">
              <Link to="/faq" className="hidden xs:block">
                <Button variant="ghost" size="sm" className="text-muted-foreground hover:text-white text-xs sm:text-base px-2 sm:px-4">
                  FAQ
                </Button>
              </Link>
              <Link to="/tarifs">
                <Button variant="ghost" size="sm" className="text-muted-foreground hover:text-white text-xs sm:text-base px-2 sm:px-4" data-testid="nav-pricing">
                  Tarifs
                </Button>
              </Link>
              {user ? (
                <Link to={user.role === "musician" ? "/musician" : "/venue"}>
                  <Button size="sm" className="bg-primary hover:bg-primary/90 rounded-full px-3 sm:px-6 text-xs sm:text-base" data-testid="nav-dashboard">
                    Dashboard
                  </Button>
                </Link>
              ) : (
                <Link to="/auth">
                  <Button size="sm" className="bg-primary hover:bg-primary/90 rounded-full px-2.5 sm:px-6 text-xs sm:text-base whitespace-nowrap" data-testid="nav-login">
                    Connexion
                  </Button>
                </Link>
              )}
            </div>
          </div>
        </div>
      </nav>

      {/* 🎁 Bannière Offre Promotionnelle - Cachée si utilisateur PRO */}
      {!isPro && promoOpen !== null && (
        <div className="fixed top-16 left-0 right-0 z-40 bg-gradient-to-r from-purple-600 via-pink-600 to-orange-600 text-white py-3 px-4 shadow-lg" data-testid="landing-top-banner">
          <div className="max-w-7xl mx-auto text-center">
            {!promoOpen ? (
              <p className="font-semibold text-sm sm:text-base"><CommunityCounts /></p>
            ) : (
            <p className="font-semibold text-sm sm:text-base flex items-center justify-center gap-2 flex-wrap" data-testid="launch-offer-banner">
              <span>🎁 <span className="font-bold">OFFRE DE LANCEMENT</span> • Établissements : <span className="underline">6 mois gratuits</span> (mensuel) ou <span className="underline">7 mois</span> (annuel) •</span>
              <PromoCounter variant="banner" />
            </p>
            )}
          </div>
        </div>
      )}

      {/* Hero Section - Ajuster padding-top si bannière masquée */}
      <section className={`relative ${isPro ? 'pt-20 sm:pt-32' : 'pt-32 sm:pt-40'} pb-16 sm:pb-24 overflow-hidden min-h-[80vh] sm:min-h-screen flex items-center`}>
        <div 
          className="absolute inset-0 z-0"
          style={{
            backgroundImage: `url(https://images.pexels.com/photos/1692695/pexels-photo-1692695.jpeg)`,
            backgroundSize: 'cover',
            backgroundPosition: 'center',
          }}
        >
          <div className="absolute inset-0 bg-background/90"></div>
        </div>
        
        <div className="relative z-10 w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 sm:gap-12 items-center">
            <div className="space-y-6 sm:space-y-8 w-full">
              <p className="text-lg sm:text-2xl font-semibold bg-gradient-to-r from-purple-400 via-pink-500 to-cyan-400 bg-clip-text text-transparent animate-fade-up text-center" data-testid="pioneer-message-landing">
                Soyez les pionniers de la nouvelle connexion musicale
              </p>

              <LaunchCountdown />

              <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-primary/10 border border-primary/30">
                <Radio className="w-4 h-4 text-primary animate-pulse" />
                <span className="font-mono text-xs uppercase tracking-wider text-primary">
                  Plateforme Live Music
                </span>
              </div>

              <h1 className="font-heading font-bold text-3xl sm:text-5xl md:text-7xl tracking-tight leading-tight sm:leading-none animate-fade-up">
                Connectez les
                <span className="block text-gradient">Musiciens & les Scènes locales</span>
              </h1>
              
              <p className="text-base sm:text-lg md:text-xl text-muted-foreground leading-relaxed max-w-lg animate-fade-up animation-delay-100">
                Trouvez les meilleurs spots pour jouer ou découvrez des talents locaux. 
                La plateforme qui fait vibrer la scène musicale locale.
              </p>
              
              <div className="flex flex-col gap-3 sm:gap-4 animate-fade-up animation-delay-200 w-full max-w-md mx-auto sm:mx-0">
                <Link to="/tarifs" className="w-full">
                  <Button 
                    size="lg" 
                    className="bg-gradient-to-r from-cyan-500 to-cyan-400 hover:from-cyan-600 hover:to-cyan-500 text-white rounded-full px-8 py-6 sm:py-7 font-heading font-semibold text-base sm:text-lg hover:shadow-[0_0_30px_rgba(6,182,212,0.5)] hover:-translate-y-1 transition-all w-full"
                    data-testid="hero-musician-btn"
                  >
                    <Guitar className="w-5 h-5 mr-2" />
                    Je suis un musicien
                  </Button>
                </Link>
                <Link to="/venue-register" className="w-full" onClick={guard(["venue"])}>
                  <Button 
                    size="lg" 
                    className="bg-primary hover:bg-primary/90 rounded-full px-8 py-6 sm:py-7 font-heading font-semibold text-base sm:text-lg hover:shadow-[0_0_30px_rgba(217,70,239,0.6)] hover:-translate-y-1 transition-all w-full"
                    data-testid="hero-venue-btn"
                  >
                    <Mic2 className="w-5 h-5 mr-2" />
                    Je suis un établissement
                  </Button>
                </Link>
                <Link to="/auth?role=melomane" className="w-full" onClick={guard(["melomane"])}>
                  <Button 
                    size="lg" 
                    className="bg-gradient-to-r from-orange-500 to-amber-500 hover:from-orange-600 hover:to-amber-600 text-white rounded-full px-8 py-6 sm:py-7 font-heading font-semibold text-base sm:text-lg hover:shadow-[0_0_30px_rgba(249,115,22,0.5)] hover:-translate-y-1 transition-all w-full"
                    data-testid="hero-melomane-btn"
                  >
                    <Music2 className="w-5 h-5 mr-2" />
                    Je suis mélomane
                  </Button>
                </Link>
              </div>
            </div>
            
            <div className="relative hidden lg:block">
              <div className="mb-8 text-center animate-fade-up" data-testid="hero-socials">
                <p className="font-heading font-semibold text-lg mb-4">Suivez Jam Connexion</p>
                <JamSocialLinks large className="gap-5" />
              </div>
              <div className="relative rounded-3xl overflow-hidden neon-border animate-pulse-glow" style={{backgroundColor: '#0a0014'}}>
                <img 
                  src="/logo-jamconnexion-hero.png"
                  alt="Jam Connexion - Connectez musiciens et scènes locales"
                  className="w-full h-[500px] object-contain p-6"
                  data-testid="hero-logo"
                />
                <div className="absolute inset-0 bg-gradient-to-t from-background via-transparent to-transparent"></div>
                <div className="absolute inset-0 bg-gradient-to-r from-background/60 via-transparent to-background/60"></div>
              </div>
              
              {showStats && stats.venues > 100 && (
                <div className="absolute -bottom-6 -left-6 glassmorphism rounded-2xl p-4 animate-float">
                  <div className="flex items-center gap-3">
                    <div className="w-12 h-12 rounded-full bg-secondary/20 flex items-center justify-center">
                      <MapPin className="w-6 h-6 text-secondary" />
                    </div>
                    <div>
                      <p className="font-heading font-semibold text-white">+{stats.venues}</p>
                      <p className="text-sm text-muted-foreground">Établissements</p>
                    </div>
                  </div>
                </div>
              )}
              
              {showStats && stats.musicians > 100 && (
                <div className="absolute -top-6 -right-6 glassmorphism rounded-2xl p-4 animate-float animation-delay-200">
                  <div className="flex items-center gap-3">
                    <div className="w-12 h-12 rounded-full bg-primary/20 flex items-center justify-center">
                      <Users className="w-6 h-6 text-primary" />
                    </div>
                    <div>
                      <p className="font-heading font-semibold text-white">+{stats.musicians}</p>
                      <p className="text-sm text-muted-foreground">Musiciens</p>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* How It Works Section - 3 Steps */}
      <section className="py-24 md:py-32 relative">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="font-heading font-semibold text-3xl md:text-5xl tracking-tight mb-4">
              Comment ça <span className="text-gradient">marche</span>
            </h2>
            <p className="text-muted-foreground text-lg max-w-2xl mx-auto">
              Commencez en 3 étapes simples - rejoignez des centaines de musiciens et d'établissements
            </p>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8 relative">
            {/* Connecting lines for desktop */}
            <div className="hidden md:block absolute top-24 left-0 right-0 h-0.5 bg-gradient-to-r from-transparent via-primary/30 to-transparent"></div>
            
            {[
              {
                step: "1",
                icon: <User className="w-10 h-10" />,
                title: "Inscrivez-vous",
                description: "Créez votre compte en 2 minutes. Choisissez votre rôle : musicien, établissement ou mélomane.",
                highlight: "Gratuit pour les musiciens"
              },
              {
                step: "2",
                icon: <Edit className="w-10 h-10" />,
                title: "Complétez votre profil",
                description: "Ajoutez vos photos, styles musicaux, disponibilités et toutes les infos pour vous démarquer.",
                highlight: "Profil en 5 minutes"
              },
              {
                step: "3",
                icon: <Music className="w-10 h-10" />,
                title: "Connectez-vous",
                description: "Trouvez des opportunités près de chez vous, échangez avec la communauté et organisez vos concerts.",
                highlight: "Résultats immédiats"
              }
            ].map((item, index) => (
              <div 
                key={`step-${item.step}`}
                className="relative p-8 rounded-3xl bg-gradient-to-b from-white/5 to-transparent border border-white/10 backdrop-blur-sm hover:border-primary/30 transition-all group hover:scale-105"
              >
                {/* Step number badge */}
                <div className="absolute -top-6 left-1/2 transform -translate-x-1/2 w-12 h-12 rounded-full bg-primary flex items-center justify-center font-heading font-bold text-2xl shadow-[0_0_20px_rgba(217,70,239,0.6)] z-10">
                  {item.step}
                </div>
                
                <div className="pt-8 text-center">
                  <div className="w-20 h-20 rounded-2xl bg-primary/10 flex items-center justify-center text-primary mb-6 group-hover:scale-110 transition-transform mx-auto">
                    {item.icon}
                  </div>
                  <h3 className="font-heading font-semibold text-2xl mb-3">{item.title}</h3>
                  <p className="text-muted-foreground mb-4 leading-relaxed">{item.description}</p>
                  <span className="inline-block px-4 py-2 rounded-full bg-secondary/20 text-secondary text-sm font-semibold">
                    ✨ {item.highlight}
                  </span>
                </div>
              </div>
            ))}
          </div>
          
          {/* CTA après les étapes */}
          <div className="text-center mt-16">
            <Link to="/auth" onClick={guard(["venue", "musician", "melomane"])} data-testid="landing-start-now">
              <Button 
                size="lg"
                className="bg-primary hover:bg-primary/90 rounded-full px-12 py-7 font-heading font-semibold text-lg hover:shadow-[0_0_30px_rgba(217,70,239,0.6)] hover:-translate-y-1 transition-all"
              >
                Commencer maintenant
                <ArrowRight className="w-5 h-5 ml-2" />
              </Button>
            </Link>
            <p className="text-muted-foreground text-sm mt-4">
              🎁 Musicien PRO : 2 mois gratuits (3 en annuel) • puis 4,99€/mois
            </p>
          </div>
        </div>
      </section>

      {/* Testimonials Section - DÉSACTIVÉE jusqu'à avoir de vrais avis */}
      {/* 
      <section className="py-24 md:py-32 relative overflow-hidden">
        ... Section témoignages commentée ...
        À activer quand il y aura de vrais avis d'utilisateurs
      </section>
      */}

      {/* Pricing Preview */}
      {/* Build 324p — Établissement + Musicien gratuit côte à côte, PRO dessous, mélomane ensuite */}
      <section className="py-24 md:py-32 relative" data-testid="landing-offers">
        <div className="absolute inset-0 bg-gradient-to-tr from-primary/5 via-transparent to-secondary/5"></div>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 items-stretch">
            <div className="glassmorphism rounded-3xl p-8 neon-border relative overflow-hidden h-full flex flex-col">
              {/* Badge Promo */}
              <div className="absolute top-0 right-0 bg-gradient-to-r from-orange-500 to-pink-500 text-white px-4 py-1 rounded-bl-2xl font-bold text-xs">
                🎁 OFFRE LIMITÉE
              </div>
              
              <div className="text-center mb-6">
                <p className="font-mono text-xs uppercase tracking-wider text-primary mb-2">Établissements</p>
                <div className="flex items-baseline justify-center gap-1">
                  <span className="font-heading font-bold text-5xl">9,99€</span>
                  <span className="text-muted-foreground">/mois</span>
                </div>
                <div className="mt-3 space-y-1">
                  {promoOpen === false ? (
                    <>
                      <p className="text-orange-400 font-bold text-lg" data-testid="landing-venue-offer">🎁 3 mois gratuits (mensuel)</p>
                      <p className="text-secondary text-sm font-medium">ou 4 mois gratuits en annuel</p>
                    </>
                  ) : (
                    <>
                      <p className="text-orange-400 font-bold text-lg" data-testid="landing-venue-offer">🎁 6 mois gratuits (mensuel)</p>
                      <p className="text-xs text-muted-foreground">offre de lancement pour les premiers établissements</p>
                      <p className="text-secondary text-sm font-medium">ou 7 mois gratuits en annuel</p>
                    </>
                  )}
                </div>
              </div>
              
              {/* Compteur de places restantes */}
              <div className="mb-6">
                <PromoCounter variant="card" />
              </div>
              
              <ul className="space-y-4 mb-8">
                {[
                  "Profil établissement complet et géolocalisé sur la carte interactive",
                  "Trouvez musiciens et groupes par style, instrument, ville ou département",
                  "Publiez vos créneaux : musiciens et groupes candidatent, vous choisissez",
                  "Concerts, bœufs, karaokés et spectacles, en date unique ou en série",
                  "DJ, animateurs et artistes de spectacle : confiez-leur vos soirées",
                  "Messagerie directe avec les musiciens et les groupes",
                  "Disponibilités des groupes et propositions de prestation",
                  "Planning des artistes, cachets et factures",
                  "Assistant GUSO : récupérez les infos de déclaration des musiciens",
                  "Alertes aux mélomanes proches et présence dans l'email du jeudi",
                  "Badge établissement vérifié"
                ].map((item, index) => (
                  <li key={`musician-feature-${index}`} className="flex items-center gap-3">
                    <div className="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center">
                      <Check className="w-4 h-4 text-primary" />
                    </div>
                    <span className="text-foreground">{item}</span>
                  </li>
                ))}
              </ul>
              
              <Link to="/auth?role=venue" onClick={guard(["venue"])} className="mt-auto">
                <Button 
                  className="w-full bg-primary hover:bg-primary/90 rounded-full py-6 font-heading font-semibold hover:shadow-[0_0_20px_rgba(217,70,239,0.5)] transition-all"
                  data-testid="pricing-cta"
                >
                  Commencer l'essai gratuit
                  <ArrowRight className="w-5 h-5 ml-2" />
                </Button>
              </Link>
            </div>
            <div className="glassmorphism rounded-3xl p-8 neon-border h-full flex flex-col" data-testid="landing-free-musician">
              <div className="text-center mb-6">
                <div className="w-16 h-16 rounded-full bg-cyan-500/20 flex items-center justify-center mx-auto mb-4">
                  <Music className="w-8 h-8 text-cyan-400" />
                </div>
                <p className="font-mono text-xs uppercase tracking-wider text-cyan-400 mb-2">Profil Musicien</p>
                <span className="font-heading font-bold text-5xl text-gradient">Gratuit</span>
                <p className="text-cyan-400 mt-2 font-medium">Sans abonnement, sans limite de durée</p>
              </div>
              <ul className="space-y-4 mb-8">
                {[
                  "Profil musicien & groupes (bio, styles, médias), membres invités par code",
                  "Carte interactive avec géolocalisation des établissements et fiches détaillées",
                  "Candidatures visibles en cliquant sur le profil des établissements : postulez seul ou avec votre groupe",
                  "🎤 Musiciens dispo : trouvez un zicos, un remplaçant ou un groupe",
                  "Recherche de musiciens et de groupes par région, département ou ville",
                  "🎛️ Annonces matos : vendez ou recherchez instruments, sono, lumière, pédales",
                  "🎸 Plateaux : montez une soirée à plusieurs groupes",
                  "💬 Messagerie interne : échangez avec les autres musiciens, et avec un établissement dès qu'il vous a contacté en premier, sans donner votre numéro ni votre email",
                  "Amis et notifications en temps réel",
                  "Projet Solo : DJ, animateur ou artiste de spectacle",
                  "📅 Disponibilités partagées si vous le souhaitez : recevez des propositions de prestation",
                  "Fiche technique de projet, envoyée seulement avec votre accord",
                  "« Près de chez moi » et email du jeudi des sorties"
                ].map((item, index) => (
                  <li key={`free-musician-${index}`} className="flex items-center gap-3">
                    <div className="w-6 h-6 rounded-full bg-cyan-500/20 flex items-center justify-center flex-shrink-0">
                      <Check className="w-4 h-4 text-cyan-400" />
                    </div>
                    <span className="text-foreground">{item}</span>
                  </li>
                ))}
              </ul>
              <Link to="/musician-register" onClick={guard(["musician"])} data-testid="landing-free-musician-cta" className="mt-auto">
                <Button className="w-full bg-gradient-to-r from-cyan-600 to-primary hover:opacity-90 rounded-full py-6 font-heading font-semibold transition-all">
                  Créer mon profil musicien
                  <ArrowRight className="w-5 h-5 ml-2" />
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </section>

      <section className="pb-24 md:pb-32 relative">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative">
          <div className="glassmorphism rounded-3xl p-8 md:p-12 neon-border">
            <div className="space-y-6 max-w-5xl mx-auto" data-testid="landing-pro-section">
              <h2 className="font-heading font-semibold text-3xl md:text-5xl tracking-tight">
                <span className="text-gradient">Musicien PRO</span> à 4,99€/mois
              </h2>
              <div className="bg-gradient-to-r from-cyan-500/20 to-blue-500/20 rounded-xl px-6 py-4 border border-cyan-500/30">
                <p className="text-cyan-400 font-bold text-lg mb-1">
                  🎁 2 mois gratuits (3 mois en annuel)
                </p>
                <p className="text-sm text-cyan-300 font-medium">
                  L'abonnement débute à la fin de l'essai
                </p>
                <p className="text-sm text-muted-foreground mt-1">
                  Puis 4,99€/mois ou 49,90€/an • Réservé aux majeurs • Annulable à tout moment
                </p>
              </div>
              <p className="text-muted-foreground text-lg">
                Trouvez vos prochaines scènes et gérez votre activité : DJ, animateurs de bœuf ou karaoké, artistes de spectacle et musiciens.
              </p>
              
              <ul className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {[
                  ...PRO_FEATURES.map((f) => ({ title: f.title.replace("🔎 ", ""), text: f.text })),
                  { title: "Planning automatique", text: "Chaque soirée acceptée (concert, DJ, bœuf, karaoké, spectacle, séries) s'ajoute avec son cachet" },
                ].map((item, index) => (
                  <li key={`musician-feature-${index}`} className="flex items-start gap-3" data-testid={`landing-pro-feature-${index}`}>
                    <div className="w-6 h-6 rounded-full bg-secondary/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                      <Check className="w-4 h-4 text-secondary" />
                    </div>
                    <span className="text-foreground"><strong>{item.title}</strong> <span className="text-muted-foreground">— {item.text}</span></span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* Melomanes Section */}
      <section className="py-24 md:py-32 relative">
        <div className="absolute inset-0 bg-gradient-to-tl from-purple-500/5 via-transparent to-pink-500/5"></div>
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
            <div className="glassmorphism rounded-3xl p-8 neon-border order-2 lg:order-1">
              <div className="text-center mb-6">
                <div className="w-16 h-16 rounded-full bg-purple-500/20 flex items-center justify-center mx-auto mb-4">
                  <Music2 className="w-8 h-8 text-purple-400" />
                </div>
                <p className="font-mono text-xs uppercase tracking-wider text-purple-400 mb-2">Profil Mélomane</p>
                <div className="flex items-baseline justify-center gap-2">
                  <span className="font-heading font-bold text-5xl text-gradient">Gratuit</span>
                </div>
                <p className="text-purple-400 mt-2 font-medium">100% gratuit, toujours</p>
              </div>
              
              <ul className="space-y-4 mb-8">
                {[
                  "Carte interactive avec géolocalisation des établissements",
                  "« Près de chez moi » : concerts, bœufs, karaokés et spectacles autour de vous",
                  "Alertes au choix (types, rayon 10/30/50 km, notification ou email)",
                  "Email du jeudi : les sorties du week-end près de chez vous",
                  "Suivi de vos établissements favoris et de vos participations"
                ].map((item, index) => (
                  <li key={`musician-feature-${index}`} className="flex items-center gap-3">
                    <div className="w-6 h-6 rounded-full bg-purple-500/20 flex items-center justify-center">
                      <Check className="w-4 h-4 text-purple-400" />
                    </div>
                    <span className="text-foreground">{item}</span>
                  </li>
                ))}
              </ul>
              
              <Link to="/auth?role=melomane" onClick={guard(["melomane"])}>
                <Button 
                  className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 rounded-full py-6 font-heading font-semibold hover:shadow-[0_0_20px_rgba(168,85,247,0.5)] transition-all"
                >
                  Créer mon profil mélomane
                  <ArrowRight className="w-5 h-5 ml-2" />
                </Button>
              </Link>
            </div>
            
            <div className="space-y-6 order-1 lg:order-2">
              <h2 className="font-heading font-semibold text-3xl md:text-5xl tracking-tight">
                Gratuit pour les <span className="bg-gradient-to-r from-purple-400 to-pink-400 bg-clip-text text-transparent">mélomanes</span>
              </h2>
              <p className="text-muted-foreground text-lg">
                Passionnés de musique live ? Découvrez tous les concerts, bœufs, karaokés et spectacles près de chez vous. 
                Participez à la vie musicale locale et ne ratez plus aucun événement !
              </p>
              
              <ul className="space-y-4">
                {[
                  "Repérer les établissements sur la carte interactive géolocalisée",
                  "Voir tous les événements à proximité, avec l'artiste et le prix d'entrée",
                  "Marquer votre participation aux concerts",
                  "Suivre vos établissements favoris",
                  "Recevoir des notifications (J-3 et Jour J)"
                ].map((item, index) => (
                  <li key={`musician-feature-${index}`} className="flex items-center gap-3">
                    <div className="w-6 h-6 rounded-full bg-purple-500/20 flex items-center justify-center">
                      <Check className="w-4 h-4 text-purple-400" />
                    </div>
                    <span className="text-foreground">{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* FAQ Section */}
      <section className="py-24 md:py-32 relative">
        <div className="absolute inset-0 bg-gradient-to-b from-purple-500/5 via-transparent to-transparent" />
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
          <div className="text-center mb-16">
            <h2 className="font-heading font-bold text-4xl md:text-5xl mb-4">
              <span className="text-gradient">Questions Fréquentes</span>
            </h2>
            <p className="text-muted-foreground text-lg">
              Trouvez rapidement les réponses à vos questions
            </p>
          </div>

          <div className="space-y-4">
            {[
              {
                question: "L'inscription est-elle payante ?",
                answer: "🎸 Musiciens et mélomanes : l'inscription est gratuite. L'option Musicien PRO (réservée aux majeurs) offre 2 mois gratuits en mensuel ou 3 mois en annuel, puis 4,99€/mois — 49,90€/an. 🎤 Établissements : pendant l'offre de lancement, 6 mois gratuits (7 mois en annuel), puis 3 mois gratuits (4 mois en annuel) une fois l'offre terminée ; ensuite 9,99€/mois — 99,99€/an. En s'abonnant pendant l'essai, on garde ses jours gratuits restants. Tous les abonnements sont annulables à tout moment."
              },
              {
                question: "Comment fonctionne la mise en relation ?",
                answer: "Les établissements peuvent rechercher des musiciens par style, localisation et disponibilité. Ils peuvent ensuite les contacter directement via la messagerie interne de la plateforme."
              },
              {
                question: "Jam Connexion garantit-il des concerts ?",
                answer: "Non. Jam Connexion est une plateforme de mise en relation uniquement. Nous ne garantissons ni concerts, ni contrats, ni rémunération. Les accords se font directement entre musiciens et établissements."
              },
              {
                question: "Puis-je résilier mon abonnement ?",
                answer: "Oui. L'abonnement est sans engagement et peut être résilié à tout moment. La résiliation prend effet à la date anniversaire du mois suivant."
              },
              {
                question: "Mes données sont-elles protégées ?",
                answer: "Oui. Toutes les données personnelles sont traitées conformément au RGPD. Vous disposez de droits d'accès, de rectification, de suppression et d'opposition."
              },
              {
                question: "Comment contacter le support ?",
                answer: "Pour toute question ou assistance, vous pouvez nous contacter à : contactjamconnexion@gmail.com"
              }
            ].map((faq, index) => (
              <div
                key={`faq-${index}`}
                className="glassmorphism rounded-lg overflow-hidden border border-white/10 hover:border-primary/30 transition-all"
              >
                <button
                  onClick={() => setOpenFAQ(openFAQ === index ? null : index)}
                  className="w-full px-6 py-4 flex items-center justify-between text-left hover:bg-white/5 transition-colors"
                >
                  <span className="font-semibold text-white">{faq.question}</span>
                  {openFAQ === index ? (
                    <ChevronUp className="w-5 h-5 text-primary flex-shrink-0" />
                  ) : (
                    <ChevronDown className="w-5 h-5 text-muted-foreground flex-shrink-0" />
                  )}
                </button>
                {openFAQ === index && (
                  <div className="px-6 pb-4 text-muted-foreground">
                    {faq.answer}
                  </div>
                )}
              </div>
            ))}
          </div>

          <div className="text-center mt-12">
            <Link to="/faq">
              <Button variant="outline" className="group">
                Voir toutes les questions
                <ArrowRight className="ml-2 w-4 h-4 group-hover:translate-x-1 transition-transform" />
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/10 py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row items-center justify-between gap-6">
            <div className="flex items-center gap-2">
              <img src="/logo-jamconnexion.png" alt="Jam Connexion" className="w-8 h-8 rounded-full object-cover shrink-0 shadow-[0_0_12px_rgba(168,85,247,0.45)]" data-testid="brand-logo" />
              <span className="font-heading font-bold text-gradient">Jam Connexion</span>
            </div>
            
            <p className="text-muted-foreground text-sm">
              © 2026 Jam Connexion. Tous droits réservés.
            </p>

            <div className="flex items-center gap-4 flex-wrap justify-center">
              <JamSocialLinks />
              <ContactButton testId="landing-footer-contact-btn" />
            </div>
            
            <div className="flex flex-wrap items-center justify-center gap-x-6 gap-y-2">
              <Link to="/pricing" className="text-muted-foreground hover:text-white text-sm transition-colors">
                Tarifs
              </Link>
              <Link to="/faq" className="text-muted-foreground hover:text-white text-sm transition-colors">
                FAQ
              </Link>
              <Link to="/blog" className="text-muted-foreground hover:text-white text-sm transition-colors" data-testid="footer-blog-link">
                Blog
              </Link>
              <Link to="/a-propos" className="text-muted-foreground hover:text-white text-sm transition-colors" data-testid="footer-about-link">
                À propos
              </Link>
              <Link to="/cookies" className="text-muted-foreground hover:text-white text-sm transition-colors" data-testid="footer-cookies-link">
                Cookies
              </Link>
              <Link to="/confidentialite" className="text-muted-foreground hover:text-white text-sm transition-colors" data-testid="footer-privacy-link">
                Confidentialité
              </Link>
              <Link to="/contact" className="text-muted-foreground hover:text-white text-sm transition-colors" data-testid="footer-contact-link">
                Contact
              </Link>
              <Link to="/auth" className="text-muted-foreground hover:text-white text-sm transition-colors">
                Connexion
              </Link>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
