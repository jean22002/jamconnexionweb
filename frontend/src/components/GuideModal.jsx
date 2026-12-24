import React, { useState } from 'react';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from './ui/dialog';
import { Button } from './ui/button';
import { 
  MapPin, Search, Calendar, Users, Bell, Trophy, 
  Award, MessageSquare, Heart, Music, Building2, 
  ChevronRight, ChevronLeft, HelpCircle, Locate,
  Radio, Filter, Share2, Star, UserPlus, Music2, Plus
} from 'lucide-react';

// Build 327b — guide des festivals / associations / organisateurs
const GStep = ({ intro, items }) => (
  <div className="space-y-4">
    <p className="text-muted-foreground">{intro}</p>
    <div className="space-y-3 text-left max-w-md mx-auto">
      {items.map(([Icon, t, x]) => (
        <div key={t} className="flex items-start gap-3">
          <Icon className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
          <div><p className="font-semibold">{t}</p><p className="text-sm text-muted-foreground">{x}</p></div>
        </div>
      ))}
    </div>
  </div>
);

const organizerSteps = (word) => [
  { title: `🎪 Bienvenue sur Jam Connexion !`, icon: <Building2 className="w-12 h-12 text-primary" />, content: (
    <GStep intro={`Préparez la programmation de votre ${word}, recevez des candidatures ciblées et sélectionnez vos artistes.`} items={[
      [Star, "Mêmes conditions qu'un établissement", "Essai gratuit et abonnement identiques, détaillés sur la page Tarifs."],
      [Users, "Groupes, solistes, DJ, animateurs", "Recrutez tous les types d'artistes inscrits sur Jam Connexion."],
    ]} />) },
  { title: `🏷️ Le profil de votre ${word}`, icon: <Building2 className="w-12 h-12 text-cyan-500" />, content: (
    <GStep intro="Une fiche attractive, sans lieu fixe obligatoire." items={[
      [Share2, "Présentation", "Logo, galerie, présentation, styles recherchés, site et réseaux sociaux."],
      [MapPin, "Adresse de l'organisation", "Masquée par défaut : seule la ville apparaît. Vous pouvez choisir de l'afficher dans votre profil."],
    ]} />) },
  { title: "📅 Vos événements", icon: <Calendar className="w-12 h-12 text-purple-500" />, content: (
    <GStep intro="Onglet 🎪 : créez chaque événement une seule fois." items={[
      [Calendar, "Dates et scènes", "Nom, période (du… au…), scènes et styles recherchés."],
      [MapPin, "Lieu réel", "C'est le lieu de l'événement qui sert à la carte, aux recherches par région et aux alertes, jamais l'adresse administrative."],
    ]} />) },
  { title: "📣 Appels à candidatures", icon: <Plus className="w-12 h-12 text-green-500" />, content: (
    <GStep intro="« Appel à candidatures » sur la fiche de l'événement pré-remplit le formulaire." items={[
      [Plus, "Plusieurs appels", "Une journée, une scène ou un style par appel, même plusieurs le même jour."],
      [Filter, "Précisions", "Type d'artiste, styles, nombre de places, durée de prestation, conditions de rémunération et date limite facultative."],
    ]} />) },
  { title: "✅ Sélection des artistes", icon: <UserPlus className="w-12 h-12 text-amber-500" />, content: (
    <GStep intro="Onglet Candidatures : consultez profils, vidéos et liens, puis choisissez." items={[
      [MessageSquare, "Échanger", "Contactez les candidats par la messagerie interne."],
      [Users, "Plusieurs places", "Acceptez jusqu'au nombre de places : l'appel reste ouvert tant qu'il en reste, les non-retenus sont prévenus ensuite."],
    ]} />) },
  { title: "🎶 Programmation & publication", icon: <Radio className="w-12 h-12 text-pink-500" />, content: (
    <GStep intro="« Programmation » montre les appels ouverts, les candidatures en cours et les prestations confirmées." items={[
      [Calendar, "Privée par défaut", "Rien n'est public tant que vous n'avez pas cliqué sur « Publier la programmation »."],
      [Bell, "Après publication", "Votre programmation apparaît dans l'agenda, les alertes locales des mélomanes et le mail du jeudi."],
    ]} />) },
  { title: "🔎 Groupes & artistes", icon: <Search className="w-12 h-12 text-cyan-500" />, content: (
    <GStep intro="Allez aussi chercher les artistes vous-même." items={[
      [Filter, "4 types", "Groupes, Artistes, Animateurs et DJ, avec filtres par style, région et département."],
      [Calendar, "Disponibilités partagées", "Consultez les dates libres et envoyez une proposition de prestation."],
      [Award, "Assistant GUSO", "Disponible seulement pour une prestation déclarée au GUSO, si ce dispositif vous concerne."],
    ]} />) },
];

const GuideModal = ({ isOpen, onClose, userRole, venueType }) => {
  const [currentStep, setCurrentStep] = useState(0);

  // Guides adaptés selon le profil
  const guides = {
    musician: [
      {
        title: "🎸 Bienvenue Musicien !",
        icon: <Music className="w-12 h-12 text-primary" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Jam Connexion est votre plateforme pour trouver des opportunités de concerts, 
              rencontrer d'autres musiciens et vous faire connaître auprès des établissements locaux.
            </p>
            <div className="bg-primary/10 p-4 rounded-lg">
              <p className="font-semibold text-primary mb-2">🎁 Votre compte est gratuit !</p>
              <p className="text-sm text-muted-foreground">
                Profil, candidatures, messagerie et carte sont gratuits. L'option facultative Musicien PRO (réservée aux majeurs) ajoute le planning, la comptabilité, les factures et les statistiques.
              </p>
            </div>
          </div>
        )
      },
      {
        title: "🗺️ La Carte Interactive",
        icon: <MapPin className="w-12 h-12 text-cyan-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Découvrez tous les établissements qui recherchent des musiciens près de chez vous.
            </p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Filter className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Filtres avancés</p>
                  <p className="text-sm text-muted-foreground">
                    Filtrez par style musical, distance, et type d'établissement
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Search className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Recherche géographique</p>
                  <p className="text-sm text-muted-foreground">
                    Cherchez des établissements dans une ville spécifique
                  </p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "📍 Près de chez moi",
        icon: <Radio className="w-12 h-12 text-cyan-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">Sous la carte (profil Musicien ou DJ), retrouvez les sorties autour de vous.</p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Filter className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Vos types d'événements</p>
                  <p className="text-sm text-muted-foreground">Cochez concerts, bœufs, spectacles ou karaokés : votre choix est mémorisé.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <MapPin className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Rayon 10, 30 ou 50 km</p>
                  <p className="text-sm text-muted-foreground">Votre ville d'abord, puis les alentours, avec l'artiste et le prix d'entrée.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Bell className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Email du jeudi</p>
                  <p className="text-sm text-muted-foreground">Chaque jeudi à 12h30, les sorties du week-end proposées par les établissements inscrits (désactivable dans vos paramètres).</p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "🎧 DJ, animateurs & PRO",
        icon: <Music2 className="w-12 h-12 text-orange-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">Les établissements peuvent vous confier une soirée.</p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Users className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Projet Solo</p>
                  <p className="text-sm text-muted-foreground">Indiquez DJ, Animateur de bœuf, Animateur karaoké ou Artiste de spectacle pour être trouvé.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Calendar className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Invitations & séries</p>
                  <p className="text-sm text-muted-foreground">Acceptez ou refusez une soirée ou toute une série de dates en un clic.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Award className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Musicien PRO</p>
                  <p className="text-sm text-muted-foreground">Planning automatique, comptabilité (cachets, factures, exports), statistiques, recherche de scènes et Assistant GUSO (transmission confidentielle de vos infos à l’établissement qui vous déclare). 2 mois offerts (3 en annuel), réservé aux majeurs.</p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "📍 Mode En Déplacement",
        icon: <Locate className="w-12 h-12 text-orange-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              <strong>Le bouton "Localisation"</strong> vous permet d'activer une géolocalisation temporaire de 24h.
            </p>
            <div className="bg-orange-500/10 border border-orange-500/30 p-4 rounded-lg space-y-3">
              <p className="font-semibold text-orange-400">À quoi ça sert ?</p>
              <ul className="text-sm text-muted-foreground space-y-2">
                <li className="flex items-start gap-2">
                  <ChevronRight className="w-4 h-4 text-orange-400 flex-shrink-0 mt-0.5" />
                  <span>Vous êtes en vacances ou en déplacement dans une autre ville</span>
                </li>
                <li className="flex items-start gap-2">
                  <ChevronRight className="w-4 h-4 text-orange-400 flex-shrink-0 mt-0.5" />
                  <span>Activez votre position temporaire pour apparaître aux établissements locaux</span>
                </li>
                <li className="flex items-start gap-2">
                  <ChevronRight className="w-4 h-4 text-orange-400 flex-shrink-0 mt-0.5" />
                  <span>Trouvez des opportunités de concerts lors de vos déplacements</span>
                </li>
              </ul>
            </div>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Radio className="w-4 h-4" />
              <span>Deux options : GPS automatique ou saisie manuelle</span>
            </div>
          </div>
        )
      },
      {
        title: "👥 Groupes Musicaux",
        icon: <Users className="w-12 h-12 text-purple-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Créez ou rejoignez des groupes pour postuler ensemble aux événements.
            </p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Plus className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Créer un groupe</p>
                  <p className="text-sm text-muted-foreground">
                    Définissez votre style, répertoire et durée de spectacle
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Share2 className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Code d'invitation</p>
                  <p className="text-sm text-muted-foreground">
                    Chaque groupe génère automatiquement un code unique pour inviter des membres
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Calendar className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Disponibilités partagées</p>
                  <p className="text-sm text-muted-foreground">
                    Si vous le souhaitez, les établissements voient vos dates libres (sans aucun détail) et vous envoient une proposition de prestation
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Share2 className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Fiche technique</p>
                  <p className="text-sm text-muted-foreground">
                    Déposez la fiche technique du projet : elle n’est envoyée qu’aux établissements dont vous acceptez la demande
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Calendar className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Dates « indispo » & propositions</p>
                  <p className="text-sm text-muted-foreground">Dans le planning du groupe, l'administrateur bloque des dates et répond aux propositions (« Intéressé » ou « Décliner »). Rien n'est réservé automatiquement : la suite se fait par messagerie.</p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "🔎 Musiciens, groupes & artistes",
        icon: <Search className="w-12 h-12 text-cyan-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">Trouvez les bons partenaires grâce aux filtres.</p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Filter className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Onglet Musiciens</p>
                  <p className="text-sm text-muted-foreground">Les filtres s'additionnent : « Musiciens GUSO », « Animateurs de bœuf », « karaoké » ou « spectacle » affichent tous les profils correspondant à au moins un filtre. « Tout afficher » remet la liste complète.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Users className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Onglet Groupes & artistes</p>
                  <p className="text-sm text-muted-foreground">4 boutons : Groupes, Artistes (musiciens solo ou spectacle), Animateurs (bœuf ou karaoké) et DJ, chacun avec ses filtres (style, type de groupe, répertoire, genre de spectacle, styles DJ, ville).</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Calendar className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">📅 Disponibilités partagées</p>
                  <p className="text-sm text-muted-foreground">N'affiche que les groupes et projets qui montrent leurs dates libres aux établissements.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <MapPin className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Où chercher</p>
                  <p className="text-sm text-muted-foreground">Résultats rangés par onglets : Tous, France, Par Région, Par Département et Autres pays.</p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "🧾 GUSO & confidentialité",
        icon: <Award className="w-12 h-12 text-emerald-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">Préparez sereinement vos déclarations GUSO.</p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Award className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Rubrique privée</p>
                  <p className="text-sm text-muted-foreground">Dans Mon profil › Infos : « Informations administratives GUSO » (numéro GUSO salarié, identité, adresse, emploi). Facultative, chiffrée, jamais visible publiquement. Le numéro de Sécurité sociale n'est jamais demandé.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Bell className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Demande d'un établissement</p>
                  <p className="text-sm text-muted-foreground">Vous recevez un email et une notification « Transmettre mes informations GUSO » : vérifiez, complétez puis confirmez vous-même la transmission, pour ce seul concert.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Star className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Musicien PRO</p>
                  <p className="text-sm text-muted-foreground">La transmission en un clic et le badge « Déclarable GUSO » sont inclus dans Musicien PRO. Les informations restent accessibles à l'établissement 3 mois après le concert.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Share2 className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Politique de confidentialité</p>
                  <p className="text-sm text-muted-foreground">Retrouvez tous les détails sur vos données dans le lien « Confidentialité » en bas de page.</p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "🏆 Badges & Trophées",
        icon: <Award className="w-12 h-12 text-yellow-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Gagnez des badges en accomplissant des actions sur la plateforme.
            </p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Trophy className="w-5 h-5 text-yellow-400 flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Classement général</p>
                  <p className="text-sm text-muted-foreground">
                    Comparez vos performances avec d'autres musiciens
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Star className="w-5 h-5 text-yellow-400 flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Badges automatiques</p>
                  <p className="text-sm text-muted-foreground">
                    Débloquez des badges en interagissant avec la communauté
                  </p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "📱 Notifications",
        icon: <Bell className="w-12 h-12 text-green-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Recevez des alertes en temps réel pour ne rien manquer.
            </p>
            <div className="bg-green-500/10 border border-green-500/30 p-4 rounded-lg space-y-2">
              <p className="font-semibold text-green-400">Vous serez notifié pour :</p>
              <ul className="text-sm text-muted-foreground space-y-1">
                <li>• Nouvelles candidatures acceptées</li>
                <li>• Invitations à animer un bœuf, un karaoké ou un spectacle (ou une série de dates)</li>
                <li>• Nouveaux événements d'établissements suivis</li>
                <li>• Sorties du week-end près de chez vous : email du jeudi à 12h30 (désactivable)</li>
                <li>• Rappels d'événements (J-3 et Jour J à 13h)</li>
                <li>• Nouveaux badges débloqués</li>
                <li>• Messages reçus</li>
                <li>• Propositions de prestation reçues par vos groupes et projets</li>
                <li>• Demandes de fiche technique et demandes d'informations GUSO</li>
              </ul>
            </div>
            <p className="text-xs text-muted-foreground" data-testid="guide-badge-note">🔴 La pastille rouge disparaît dès que vous ouvrez vos notifications et revient seulement à la prochaine nouvelle notification.</p>
          </div>
        )
      }
    ],
    venue: [
      {
        title: "🎤 Bienvenue sur Jam Connexion !",
        icon: <Building2 className="w-12 h-12 text-primary" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Jam Connexion vous aide à trouver des musiciens talentueux pour animer vos soirées.
            </p>
            <div className="bg-primary/10 p-4 rounded-lg">
              <p className="font-semibold text-primary mb-2">🎁 Offre de lancement</p>
              <p className="text-sm text-muted-foreground">
                Pendant l'offre de lancement, les premiers établissements inscrits bénéficient de 6 mois gratuits (7 mois en annuel). La durée en vigueur est affichée sur la page Tarifs.
              </p>
            </div>
          </div>
        )
      },
      {
        title: "🗺️ Votre Visibilité",
        icon: <MapPin className="w-12 h-12 text-cyan-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Votre établissement apparaît sur la carte interactive consultée par tous les musiciens.
            </p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Search className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Recherche géographique</p>
                  <p className="text-sm text-muted-foreground">
                    Les musiciens peuvent vous trouver selon leur localisation
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Filter className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Filtres par style</p>
                  <p className="text-sm text-muted-foreground">
                    Vos styles musicaux attirent les bons artistes
                  </p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "🎭 Animations & séries",
        icon: <Music2 className="w-12 h-12 text-orange-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">Publiez concerts, bœufs, karaokés et spectacles.</p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Plus className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Séries de dates</p>
                  <p className="text-sm text-muted-foreground">Créez un bœuf chaque jeudi (ou autre) en une seule fois.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Search className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Trouver un artiste</p>
                  <p className="text-sm text-muted-foreground">Onglets Musiciens et Groupes & artistes : boutons Groupes, Artistes, Animateurs, DJ et filtres adaptés.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <UserPlus className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Confier la soirée</p>
                  <p className="text-sm text-muted-foreground">Le musicien reçoit l'invitation, répond, et cachet + facture se retrouvent dans votre comptabilité.</p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "📣 Votre visibilité",
        icon: <Share2 className="w-12 h-12 text-cyan-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">Vos événements sont mis en avant automatiquement.</p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Bell className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Alertes de proximité</p>
                  <p className="text-sm text-muted-foreground">Les mélomanes proches sont prévenus (notification ou email) à chaque nouvel événement.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Radio className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Près de chez moi</p>
                  <p className="text-sm text-muted-foreground">Vos sorties apparaissent en tête chez les mélomanes et musiciens de votre ville.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Star className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Email du jeudi</p>
                  <p className="text-sm text-muted-foreground">Chaque jeudi à 12h30, vos sorties du week-end sont présentées aux mélomanes et musiciens du secteur.</p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "📅 Créer des Événements",
        icon: <Calendar className="w-12 h-12 text-orange-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Publiez vos événements pour recevoir des candidatures de musiciens.
            </p>
            <div className="bg-orange-500/10 border border-orange-500/30 p-4 rounded-lg space-y-2">
              <p className="font-semibold text-orange-400">Fonctionnalités :</p>
              <ul className="text-sm text-muted-foreground space-y-1">
                <li>• Date, heure et durée personnalisables</li>
                <li>• Type d'événement : concert, bœuf, karaoké ou spectacle</li>
                <li>• Animation confiée à un musicien inscrit (DJ, animateur, artiste) et séries de dates</li>
                <li>• Styles musicaux recherchés</li>
                <li>• Rémunération (ou bénévolat)</li>
              </ul>
            </div>
          </div>
        )
      },
      {
        title: "👥 Candidatures",
        icon: <Users className="w-12 h-12 text-purple-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Gérez les candidatures reçues et choisissez vos artistes.
            </p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <UserPlus className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Accepter ou refuser</p>
                  <p className="text-sm text-muted-foreground">
                    Les musiciens sont notifiés en temps réel
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <MessageSquare className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Messagerie directe</p>
                  <p className="text-sm text-muted-foreground">
                    Contactez les artistes pour discuter des détails
                  </p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "🎸 Groupes & artistes",
        icon: <Users className="w-12 h-12 text-cyan-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">Trouvez l'artiste idéal et proposez-lui une date.</p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Filter className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">4 boutons de type</p>
                  <p className="text-sm text-muted-foreground">Groupes, Artistes (musiciens solo ou spectacle), Animateurs (bœuf ou karaoké) et DJ, chacun avec ses filtres, plus la recherche par ville et les onglets France, Région, Département et Autres pays.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Calendar className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">📅 Disponibilités partagées</p>
                  <p className="text-sm text-muted-foreground">Ce bouton n'affiche que les artistes qui montrent leurs dates. « Consulter les disponibilités » ouvre 12 mois : vert disponible, rouge indisponible, gris non communiqué, orange déjà proposé par vous.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <MessageSquare className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Proposer une prestation</p>
                  <p className="text-sm text-muted-foreground">Cliquez sur une date verte, écrivez un message (50 caractères minimum) et envoyez. Suivi dans « Mes propositions de prestations ». Ce n'est pas une réservation : aucun contrat ni paiement automatique.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Share2 className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Fiche technique</p>
                  <p className="text-sm text-muted-foreground">Demandez la fiche technique d'un projet : l'artiste décide de vous l'envoyer.</p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "🧾 Assistant GUSO",
        icon: <Award className="w-12 h-12 text-emerald-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">Récupérez facilement les informations de déclaration de vos artistes.</p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <UserPlus className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Préparer</p>
                  <p className="text-sm text-muted-foreground">Sur un concert confirmé en mode GUSO : « Préparer les déclarations GUSO », cochez les musiciens qui jouent réellement et ajoutez si besoin des artistes externes.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Bell className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Demander & suivre</p>
                  <p className="text-sm text-muted-foreground">« Demander les informations GUSO » prévient chaque musicien. Suivez les statuts et le compteur, relancez (3 fois maximum, 24 h d'écart) et signalez « À compléter ».</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Search className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Consulter & imprimer</p>
                  <p className="text-sm text-muted-foreground">Consultez les informations transmises et imprimez un récapitulatif privé (non officiel), accessibles 3 mois après le concert.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Star className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Déclarer</p>
                  <p className="text-sm text-muted-foreground">Le bouton « Accéder au GUSO » ouvre guso.fr : vous restez responsable de la déclaration et des cotisations. Jam Connexion ne déclare rien à votre place.</p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "📱 Notifications",
        icon: <Bell className="w-12 h-12 text-green-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Restez informé de toutes les activités sur votre profil.
            </p>
            <div className="bg-green-500/10 border border-green-500/30 p-4 rounded-lg space-y-2">
              <p className="font-semibold text-green-400">Vous serez notifié pour :</p>
              <ul className="text-sm text-muted-foreground space-y-1">
                <li>• Nouvelles candidatures reçues</li>
                <li>• Nouveaux abonnés à votre établissement</li>
                <li>• Réponse des musiciens à qui vous confiez une animation</li>
                <li>• Rappels d'événements (J-3 et Jour J à 13h)</li>
                <li>• Messages reçus</li>
                <li>• Réponses à vos propositions de prestation</li>
                <li>• Informations GUSO transmises par les musiciens</li>
              </ul>
            </div>
            <p className="text-xs text-muted-foreground" data-testid="guide-badge-note">🔴 La pastille rouge disparaît dès que vous ouvrez vos notifications et revient seulement à la prochaine nouvelle notification.</p>
          </div>
        )
      }
    ],
    melomane: [
      {
        title: "🎵 Bienvenue Mélomane !",
        icon: <Music2 className="w-12 h-12 text-primary" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Découvrez tous les concerts et événements musicaux près de chez vous, 
              gratuitement et en temps réel.
            </p>
            <div className="bg-primary/10 p-4 rounded-lg">
              <p className="font-semibold text-primary mb-2">🎁 100% Gratuit</p>
              <p className="text-sm text-muted-foreground">
                Accédez à tous les événements sans limite, pour toujours : bloc « Près de chez moi », alertes et email du jeudi.
              </p>
            </div>
          </div>
        )
      },
      {
        title: "🗺️ Carte des Événements",
        icon: <MapPin className="w-12 h-12 text-cyan-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Explorez la carte pour découvrir les concerts à proximité.
            </p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Filter className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Filtres par style</p>
                  <p className="text-sm text-muted-foreground">
                    Trouvez les événements qui correspondent à vos goûts musicaux
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Calendar className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Calendrier des concerts</p>
                  <p className="text-sm text-muted-foreground">
                    Consultez tous les événements à venir
                  </p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "📍 Près de chez moi & alertes",
        icon: <Radio className="w-12 h-12 text-cyan-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">Ne manquez plus aucune sortie autour de vous.</p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Filter className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Vos types d'événements</p>
                  <p className="text-sm text-muted-foreground">Concerts, bœufs, spectacles, karaokés : cochez ce qui vous intéresse (choix mémorisé).</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Bell className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Alertes au choix</p>
                  <p className="text-sm text-muted-foreground">Rayon 10, 30 ou 50 km, par notification, email, ou désactivées.</p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Star className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Email du jeudi</p>
                  <p className="text-sm text-muted-foreground">Chaque jeudi à 12h30, les sorties du week-end proposées par les établissements inscrits autour de vous.</p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "❤️ Suivre des Établissements",
        icon: <Heart className="w-12 h-12 text-pink-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Abonnez-vous à vos bars et salles préférés pour ne manquer aucun concert.
            </p>
            <div className="bg-pink-500/10 border border-pink-500/30 p-4 rounded-lg">
              <p className="font-semibold text-pink-400 mb-2">Avantages :</p>
              <ul className="text-sm text-muted-foreground space-y-1">
                <li>• Notifications pour les nouveaux événements</li>
                <li>• Accès rapide à vos lieux favoris</li>
                <li>• Ne manquez plus aucun concert</li>
              </ul>
            </div>
          </div>
        )
      },
      {
        title: "📅 Participer aux Événements",
        icon: <Calendar className="w-12 h-12 text-orange-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Marquez votre participation aux concerts pour mieux organiser vos sorties.
            </p>
            <div className="space-y-3 text-left max-w-md mx-auto">
              <div className="flex items-start gap-3">
                <Bell className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Rappels automatiques</p>
                  <p className="text-sm text-muted-foreground">
                    Recevez une notification 3 jours avant et le jour J à 13h
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <Users className="w-5 h-5 text-primary flex-shrink-0 mt-1" />
                <div>
                  <p className="font-semibold">Voir les participants</p>
                  <p className="text-sm text-muted-foreground">
                    Découvrez combien de mélomanes seront présents
                  </p>
                </div>
              </div>
            </div>
          </div>
        )
      },
      {
        title: "📱 Notifications",
        icon: <Bell className="w-12 h-12 text-green-500" />,
        content: (
          <div className="space-y-4">
            <p className="text-muted-foreground">
              Ne manquez plus aucun événement grâce aux notifications en temps réel.
            </p>
            <div className="bg-green-500/10 border border-green-500/30 p-4 rounded-lg space-y-2">
              <p className="font-semibold text-green-400">Vous serez notifié pour :</p>
              <ul className="text-sm text-muted-foreground space-y-1">
                <li>• Nouveaux concerts des établissements suivis</li>
                <li>• Concerts, bœufs, karaokés ou spectacles ajoutés dans votre rayon (types, rayon et canal au choix)</li>
                <li>• Sorties du week-end : email du jeudi à 12h30 (désactivable)</li>
                <li>• Rappels d'événements (J-3 et Jour J à 13h)</li>
                <li>• Messages reçus</li>
              </ul>
            </div>
            <p className="text-xs text-muted-foreground" data-testid="guide-badge-note">🔴 La pastille rouge disparaît dès que vous ouvrez vos notifications et revient seulement à la prochaine nouvelle notification.</p>
          </div>
        )
      }
    ]
  };

  const ORG_WORD = { "Festival": "festival", "Association culturelle ou musicale": "association" };
  guides.organizer = [...organizerSteps(ORG_WORD[venueType] || "événement"), guides.venue[guides.venue.length - 1]];
  const currentGuide = guides[userRole] || guides.musician;
  const totalSteps = currentGuide.length;

  const handleNext = () => {
    if (currentStep < totalSteps - 1) {
      setCurrentStep(currentStep + 1);
    }
  };

  const handlePrevious = () => {
    if (currentStep > 0) {
      setCurrentStep(currentStep - 1);
    }
  };

  const handleClose = () => {
    setCurrentStep(0);
    onClose();
  };

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-full bg-primary/20 flex items-center justify-center">
              <HelpCircle className="w-6 h-6 text-primary" />
            </div>
            <span>Guide d'utilisation</span>
          </DialogTitle>
        </DialogHeader>

        <div className="space-y-6 py-4">
          {/* Current Step Content */}
          <div className="text-center mb-6">
            <div className="flex justify-center mb-4">
              {currentGuide[currentStep].icon}
            </div>
            <h3 className="text-2xl font-heading font-bold mb-4">
              {currentGuide[currentStep].title}
            </h3>
            {currentGuide[currentStep].content}
          </div>

          {/* Progress Indicators */}
          <div className="flex justify-center gap-2">
            {currentGuide.map((_, index) => (
              <div
                key={index}
                className={`h-2 rounded-full transition-all ${
                  index === currentStep
                    ? 'w-8 bg-primary'
                    : 'w-2 bg-muted'
                }`}
              />
            ))}
          </div>

          {/* Navigation Buttons */}
          <div className="flex items-center justify-between gap-4 pt-4">
            <Button
              variant="outline"
              onClick={handlePrevious}
              disabled={currentStep === 0}
            >
              <ChevronLeft className="w-4 h-4 mr-2" />
              Précédent
            </Button>

            <span className="text-sm text-muted-foreground">
              {currentStep + 1} / {totalSteps}
            </span>

            {currentStep < totalSteps - 1 ? (
              <Button onClick={handleNext}>
                Suivant
                <ChevronRight className="w-4 h-4 ml-2" />
              </Button>
            ) : (
              <Button onClick={handleClose}>
                Terminer
              </Button>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default GuideModal;
