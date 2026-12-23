import { Link } from "react-router-dom";
import { Button } from "../components/ui/button";
import { ArrowLeft, Music } from "lucide-react";

export default function CGV() {
  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 glassmorphism border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <Link to="/" className="flex items-center gap-2">
              <img src="/logo-jamconnexion.png" alt="Jam Connexion" className="w-10 h-10 rounded-full object-cover shrink-0 shadow-[0_0_12px_rgba(168,85,247,0.45)]" data-testid="brand-logo" />
              <span className="font-heading font-bold text-xl text-gradient">Jam Connexion</span>
            </Link>
            <Link to="/">
              <Button variant="ghost" className="gap-2">
                <ArrowLeft className="w-4 h-4" />
                Retour
              </Button>
            </Link>
          </div>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <h1 className="font-heading font-bold text-4xl mb-8 text-gradient">CONDITIONS GÉNÉRALES DE VENTE (CGV)</h1>
        
        <div className="glassmorphism rounded-3xl p-8 space-y-6 text-muted-foreground">
          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 1 – Objet</h2>
            <p>Les présentes Conditions Générales de Vente (CGV) encadrent les conditions des abonnements payants proposés via la plateforme Jam Connexion : l'abonnement des établissements (articles 2 à 8) et l'abonnement facultatif Musicien PRO (article 9). Les articles 4 (essai unique), 7 (droit de rétractation), 8 (facturation) et 10 à 14 s'appliquent également à l'abonnement Musicien PRO.</p>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 2 – Services proposés</h2>
            <p className="mb-2">Jam Connexion propose aux établissements un abonnement mensuel ou annuel incluant :</p>
            <ul className="list-disc list-inside space-y-1 ml-4">
              <li>Accès illimité à la plateforme</li>
              <li>Création et gestion d'événements</li>
              <li>Système de notifications broadcast aux abonnés</li>
              <li>Gestion des candidatures de musiciens</li>
              <li>Messagerie interne illimitée</li>
              <li>Visibilité dans les recherches de musiciens</li>
              <li>Visibilité auprès des mélomanes et musiciens proches (carte, bloc « Près de chez moi », alertes et email hebdomadaire du jeudi)</li>
              <li>Comptabilité des événements (cachets, statut de paiement, factures)</li>
              <li>Consultation des disponibilités partagées par les groupes et envoi de propositions de prestation (sans réservation automatique)</li>
              <li>Assistant GUSO : collecte des informations transmises par les musiciens pour préparer les déclarations GUSO (aucune déclaration n'est effectuée par Jam Connexion)</li>
            </ul>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 3 – Prix et paiement</h2>
            <p className="mb-2">L'abonnement mensuel ou annuel est facturé au tarif en vigueur affiché sur la plateforme. Le paiement s'effectue par carte bancaire via un prestataire de paiement sécurisé (Stripe).</p>
            <p>Le prix de l'abonnement peut être modifié à tout moment, mais les modifications ne s'appliqueront qu'aux nouveaux abonnements ou aux renouvellements suivants.</p>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 4 – Période d'essai</h2>
            <p>Une période d'essai gratuite est proposée lors de l'inscription ; sa durée en vigueur est affichée sur la page Tarifs (offre de lancement pour les premiers établissements inscrits, puis durée standard). Le choix de l'abonnement annuel ajoute un mois gratuit. À l'issue de cette période, l'abonnement devient payant sauf résiliation explicite avant la fin de l'essai.</p>
            <p className="mt-3" data-testid="cgv-trial-remaining">L'essai commence à l'inscription : en souscrivant pendant l'essai, l'établissement conserve uniquement les jours gratuits restants (augmentés du mois offert en cas d'abonnement annuel) ; il ne bénéficie pas d'une nouvelle période d'essai.</p>
            <p className="mt-3" data-testid="cgv-trial-once">L'essai gratuit n'est accordé qu'une seule fois par personne : un même compte, une même adresse email (y compris après suppression puis recréation du compte) ou une même carte bancaire ne peuvent en bénéficier qu'une fois. En cas de nouvel abonnement, le premier prélèvement intervient dès la souscription. Les données utilisées pour ce contrôle sont décrites à l'article 6 des CGU.</p>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 5 – Durée et renouvellement</h2>
            <p>L'abonnement est souscrit pour une durée d'un mois ou d'un an, renouvelable tacitement. Le prélèvement s'effectue automatiquement à la date anniversaire de souscription.</p>
            <p className="mt-3" data-testid="cgv-suspension">À défaut d'abonnement actif à la fin de l'essai ou après une résiliation, le compte établissement est suspendu et retiré de la carte et des recherches jusqu'à la souscription d'un nouvel abonnement ; ses données sont conservées.</p>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 6 – Résiliation</h2>
            <p>L'établissement peut résilier son abonnement à tout moment depuis son espace personnel. La résiliation prendra effet à la fin de la période d'abonnement en cours, sans remboursement de la période non utilisée.</p>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 7 – Droit de rétractation</h2>
            <p>Conformément à l'article L221-28 du Code de la consommation, l'établissement dispose d'un délai de rétractation de 14 jours à compter de la souscription de l'abonnement. Toutefois, ce droit est perdu dès lors que l'établissement a commencé à utiliser les services de la plateforme.</p>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 8 – Facturation</h2>
            <p>Une facture est automatiquement générée et envoyée par email à chaque prélèvement. Les factures sont également accessibles depuis l'espace personnel de l'établissement.</p>
          </section>

          <section data-testid="cgv-musician-pro">
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 9 – Abonnement Musicien PRO</h2>
            <p className="mb-2"><strong>9.1 Objet.</strong> L'abonnement Musicien PRO est une option facultative destinée aux musiciens, artistes, DJ et animateurs. Les fonctionnalités gratuites (profil, candidatures, messagerie, carte) restent accessibles sans abonnement. L'abonnement PRO donne notamment accès à :</p>
            <ul className="list-disc list-inside space-y-1 ml-4 mb-3">
              <li>la recherche avancée des créneaux ouverts et les alertes de nouvelles scènes ;</li>
              <li>le planning, la comptabilité des soirées (cachets, statut de paiement, dépôt et export des factures) et les statistiques détaillées ;</li>
              <li>le badge PRO, le projet solo nommé, le filtre GUSO et les filtres avancés sur la carte ;</li>
              <li>l'Assistant GUSO : la transmission confidentielle de ses informations administratives à l'établissement qui le déclare, et le badge « Déclarable GUSO ».</li>
            </ul>
            <p className="mb-2"><strong>9.2 Majorité.</strong> La souscription de l'abonnement Musicien PRO est réservée aux personnes âgées de 18 ans ou plus. Jam Connexion peut refuser ou résilier un abonnement souscrit en violation de cette condition.</p>
            <p className="mb-2"><strong>9.3 Prix.</strong> L'abonnement est proposé au tarif en vigueur affiché sur la page Tarifs au moment de la souscription, à ce jour 4,99 € TTC par mois ou 49,90 € TTC par an. Toute modification de prix ne s'applique qu'aux nouveaux abonnements ou aux renouvellements suivants.</p>
            <p className="mb-2"><strong>9.4 Période d'essai.</strong> Une période d'essai gratuite est proposée lors de la première souscription, à ce jour de 2 mois pour l'abonnement mensuel et de 3 mois pour l'abonnement annuel. Aucun prélèvement n'est effectué pendant l'essai. Sauf résiliation avant la fin de l'essai, l'abonnement devient payant à son terme. L'essai n'est accordé qu'une seule fois par personne, dans les conditions prévues à l'article 4.</p>
            <p className="mb-2"><strong>9.5 Durée et renouvellement.</strong> L'abonnement est souscrit pour un mois ou un an, renouvelable tacitement, avec prélèvement automatique à la date anniversaire.</p>
            <p className="mb-2"><strong>9.6 Résiliation.</strong> Le musicien peut résilier à tout moment depuis son espace personnel. La résiliation prend effet à la fin de la période en cours (ou de l'essai) ; l'accès aux fonctionnalités PRO reste actif jusqu'à cette date, sans remboursement de la période entamée. À l'issue, le compte repasse automatiquement en version gratuite.</p>
            <p><strong>9.7 Abonnement souscrit depuis l'application mobile.</strong> Lorsque l'abonnement est souscrit par l'intermédiaire de l'App Store (Apple) ou de Google Play, le paiement, le renouvellement, la résiliation et les éventuels remboursements sont gérés par ces plateformes, selon leurs propres conditions, depuis les réglages d'abonnement du compte Apple ou Google de l'utilisateur.</p>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 10 – Suspension pour impayé</h2>
            <p>En cas d'échec de paiement, Jam Connexion se réserve le droit de suspendre l'accès à la plateforme après notification par email. L'accès sera rétabli dès régularisation du paiement.</p>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 11 – Responsabilité</h2>
            <p>Jam Connexion ne peut être tenue responsable des dommages indirects résultant de l'utilisation ou de l'impossibilité d'utiliser la plateforme. La responsabilité de Jam Connexion est limitée au montant de l'abonnement mensuel.</p>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 12 – Modification des CGV</h2>
            <p>Jam Connexion peut modifier les présentes CGV à tout moment. Les abonnés (établissements et musiciens PRO) seront informés par email des modifications. La poursuite de l'abonnement après modification vaut acceptation des nouvelles CGV.</p>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 13 – Règlement des litiges</h2>
            <p className="mb-2">En cas de litige, l'abonné (établissement ou musicien PRO) peut saisir gratuitement le médiateur de la consommation :</p>
            <ul className="list-none ml-4 space-y-1">
              <li>• Médiateur de la consommation</li>
              <li>• Email : mediation@jamconnexion.fr</li>
            </ul>
          </section>

          <section>
            <h2 className="font-heading font-semibold text-2xl text-white mb-4">Article 14 – Droit applicable</h2>
            <p>Les présentes CGV sont soumises au droit français. En cas de litige non résolu à l'amiable, les tribunaux français seront compétents.</p>
          </section>

          <div className="pt-6 mt-6 border-t border-white/10">
            <p className="text-sm text-muted-foreground">Dernière mise à jour : Décembre 2026</p>
          </div>
        </div>

        <div className="mt-8 text-center">
          <Link to="/">
            <Button className="bg-primary hover:bg-primary/90 rounded-full gap-2">
              <ArrowLeft className="w-4 h-4" />
              Retour à l'accueil
            </Button>
          </Link>
        </div>
      </main>
    </div>
  );
}
