import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Button } from "../components/ui/button";
import { GusoLegalText } from "../components/legal/GusoLegalText";

const Section = ({ id, title, children }) => (
  <section className="space-y-3" data-testid={`privacy-${id}`}>
    <h2 className="font-heading font-semibold text-2xl text-white">{title}</h2>
    {children}
  </section>
);

const List = ({ items }) => (
  <ul className="list-disc list-inside space-y-1 ml-2">{items.map((i) => <li key={i}>{i}</li>)}</ul>
);

export default function Privacy() {
  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-50 glassmorphism border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex items-center justify-between h-16">
          <Link to="/" className="flex items-center gap-2">
            <img src="/logo-jamconnexion.png" alt="Jam Connexion" className="w-10 h-10 rounded-full object-cover shrink-0" />
            <span className="font-heading font-bold text-xl text-gradient">Jam Connexion</span>
          </Link>
          <Link to="/"><Button variant="ghost" className="gap-2" data-testid="privacy-back"><ArrowLeft className="w-4 h-4" />Retour</Button></Link>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <h1 className="font-heading font-bold text-4xl sm:text-5xl mb-3 text-gradient" data-testid="privacy-title">Politique de confidentialité</h1>
        <p className="text-sm text-muted-foreground mb-8">Dernière mise à jour : décembre 2026</p>

        <div className="glassmorphism rounded-3xl p-6 sm:p-8 space-y-10 text-muted-foreground leading-relaxed">
          <Section id="controller" title="1. Responsable du traitement">
            <p>EI Jam Connexion – 17 rue de l'Égalité, 34210 Olonzac<br />Contact : <a href="mailto:contactjamconnexion@gmail.com" className="text-primary underline">contactjamconnexion@gmail.com</a></p>
          </Section>

          <Section id="data" title="2. Données collectées">
            <p className="font-semibold text-white">Pour tous les comptes</p>
            <List items={["Adresse email et mot de passe (chiffré)", "Date de naissance (vérification de l'âge, jamais affichée)", "Informations de profil que vous choisissez de renseigner", "Données de connexion et de sécurité"]} />
            <p className="font-semibold text-white">Musiciens, groupes, DJ et artistes</p>
            <List items={["Nom, prénom ou nom de scène, ville, styles, instruments, médias", "Planning, concerts, cachets et comptabilité (abonnement Musicien PRO)", "Fiche technique d'un projet, si vous la déposez", "Informations administratives GUSO, si vous les renseignez (voir article 7)"]} />
            <p className="font-semibold text-white">Établissements</p>
            <List items={["Nom de l'établissement, représentant, adresse et coordonnées", "Événements organisés (date, type, style, rentabilité estimée, historique) pour l'outil d'analyse"]} />
            <p className="font-semibold text-white">Mélomanes</p>
            <List items={["Pseudo, ville, préférences de sorties et de notifications"]} />
          </Section>

          <Section id="purposes" title="3. Finalités et bases juridiques">
            <List items={[
              "Création et gestion du compte, mise en relation, messagerie, événements : exécution du service",
              "Abonnements, essais gratuits et facturation : exécution du contrat et obligations légales",
              "Prévention des essais en double et sécurité du site : intérêt légitime",
              "Email hebdomadaire et alertes de proximité : consentement, désactivable à tout moment",
              "Mesure d'audience et publicité : consentement (voir la politique de cookies)",
              "Assistant GUSO : exécution du service demandé par le musicien et obligations déclaratives de l'employeur",
            ]} />
          </Section>

          <Section id="visibility" title="4. Ce qui est visible par les autres utilisateurs">
            <p>Seules les informations de votre profil public sont visibles. La date de naissance et l'adresse email ne sont jamais affichées. Le numéro de téléphone est masqué par défaut et n'apparaît que si un utilisateur majeur choisit de l'afficher. Les informations administratives GUSO ne sont jamais publiques.</p>
          </Section>

          <Section id="recipients" title="5. Destinataires et prestataires">
            <p>Vos données ne sont ni vendues ni louées. Elles sont accessibles à Jam Connexion et, pour leur seule mission, à ses prestataires techniques : hébergement, envoi des emails, paiement (Stripe, App Store, Google Play ; Jam Connexion n'a jamais accès à votre numéro de carte) et, si vous l'acceptez, publicité Google. Les informations GUSO ne sont transmises qu'à l'établissement employeur concerné, après votre confirmation.</p>
          </Section>

          <Section id="trial" title="6. Essais gratuits">
            <p>Lors du démarrage d'un essai, Jam Connexion conserve une empreinte chiffrée et irréversible de l'adresse email et l'empreinte de carte fournie par Stripe, uniquement pour vérifier qu'un essai n'a pas déjà été utilisé. Ces empreintes sont conservées 3 ans après le dernier essai.</p>
          </Section>

          <Section id="guso" title="7. Assistant GUSO">
            <GusoLegalText testId="privacy-guso-text" titleClass="hidden" />
          </Section>

          <Section id="retention" title="8. Durées de conservation">
            <List items={[
              "Données du compte : pendant la durée du compte, puis suppression, sauf obligation légale",
              "Données de facturation : selon les durées légales applicables",
              "Empreintes d'essai gratuit : 3 ans après le dernier essai",
              "Informations GUSO transmises : accessibles à l'établissement 12 mois après le concert, puis seule une trace de la transmission est conservée",
              "Cookies : 13 mois maximum",
            ]} />
          </Section>

          <Section id="rights" title="9. Vos droits">
            <p>Conformément au RGPD, vous disposez de droits d'accès, de rectification, d'effacement, de limitation, d'opposition et de portabilité. Pour les exercer : <a href="mailto:contactjamconnexion@gmail.com" className="text-primary underline">contactjamconnexion@gmail.com</a>. Vous pouvez aussi déposer une réclamation auprès de la CNIL (<a href="https://www.cnil.fr" target="_blank" rel="noopener noreferrer" className="text-primary underline">cnil.fr</a>).</p>
          </Section>

          <Section id="links" title="10. Pour aller plus loin">
            <p>Consultez aussi les <Link to="/cgu" className="text-primary underline" data-testid="privacy-cgu-link">Conditions générales d'utilisation</Link> et la <Link to="/cookies" className="text-primary underline" data-testid="privacy-cookies-link">politique de cookies</Link>.</p>
          </Section>
        </div>
      </main>
    </div>
  );
}
