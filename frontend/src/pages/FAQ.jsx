import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { ArrowLeft, ChevronDown, ChevronUp } from 'lucide-react';

export default function FAQ() {
  const [openSection, setOpenSection] = useState(null);
  const [userType, setUserType] = useState('venue'); // 'venue' or 'musician'

  const toggleSection = (index) => {
    setOpenSection(openSection === index ? null : index);
  };

  const venueFAQ = [
    {
      question: "L'inscription est-elle payante ?",
      answer: "L'inscription est gratuite et inclut une période d'essai offerte dès l'inscription : 6 mois pendant l'offre de lancement réservée aux premiers établissements inscrits, puis 3 mois une fois l'offre de lancement terminée. Le choix de l'abonnement annuel ajoute 1 mois gratuit. La durée exacte en vigueur est toujours affichée sur la page Tarifs. À l'issue de cette période, l'abonnement est de 9,99 € TTC/mois (ou 99,99 €/an)."
    },
    {
      question: "Si je m'abonne pendant mon essai, est-ce que je perds mes jours gratuits ?",
      answer: "Non. L'essai n'est accordé qu'une seule fois : en vous abonnant pendant votre période d'essai, vous conservez simplement les jours gratuits restants (plus 1 mois offert si vous choisissez l'annuel). Le premier prélèvement n'intervient qu'à la fin de ces jours gratuits."
    },
    {
      question: "Que se passe-t-il si je ne m'abonne pas à la fin de l'essai ?",
      answer: "Votre compte établissement est suspendu et votre établissement est retiré de la carte et des recherches. Vos données sont conservées : il suffit de vous abonner pour réactiver votre compte et retrouver votre visibilité. Vous recevrez au maximum deux emails de rappel (le lendemain de la fin, puis deux mois après)."
    },
    {
      question: "Quels événements puis-je publier ?",
      answer: "Concerts, bœufs (jams), karaokés et spectacles. Pour un bœuf, un karaoké ou un spectacle, vous pouvez confier l'animation à un musicien inscrit (animateur ou artiste) : il reçoit une invitation, l'accepte ou la refuse, et la soirée apparaît alors dans son planning et sa comptabilité. Vous pouvez aussi créer une série de dates en une seule fois (ex. un bœuf chaque jeudi)."
    },
    {
      question: "Comment les mélomanes et musiciens découvrent-ils mes événements ?",
      answer: "Vos événements apparaissent sur la carte, dans le bloc « Près de chez moi » des mélomanes et musiciens proches, et peuvent déclencher une alerte (notification ou email) chez les mélomanes de votre secteur. Chaque jeudi à 12h30, un email gratuit présente aussi aux mélomanes et musiciens les sorties du week-end proposées par les établissements inscrits sur Jam Connexion autour de chez eux."
    },
    {
      question: "Comment trouver un DJ, un animateur ou un artiste de spectacle ?",
      answer: "Dans l'onglet Musiciens, utilisez les filtres DJ, Animateurs de bœuf, Animateurs karaoké et Artistes de spectacle, puis affinez par région, département ou ville."
    },
    {
      question: "Puis-je résilier mon abonnement à tout moment ?",
      answer: "Oui. L'abonnement est sans engagement et peut être résilié à tout moment depuis votre espace établissement ou par demande écrite. Toutefois, la résiliation prend effet à la date anniversaire du mois suivant. L'accès au service reste actif jusqu'à cette date."
    },
    {
      question: "Que se passe-t-il après la résiliation ?",
      answer: "Même après la résiliation, vous conservez l'accès aux services jusqu'à la fin de la période mensuelle en cours. Aucun nouveau prélèvement ne sera effectué après cette date."
    },
    {
      question: "Puis-je être remboursé ?",
      answer: "Un remboursement n'est pas automatique. Un remboursement mensuel peut être accordé uniquement en cas de dysfonctionnement technique majeur du site, directement imputable à Jam Connexion, et ayant empêché l'utilisation normale du service. Aucun remboursement ne sera accordé en cas de non-utilisation ou d'absence de mise en relation."
    },
    {
      question: "Jam Connexion garantit-il des musiciens ou des prestations ?",
      answer: "Non. Jam Connexion est une plateforme de mise en relation uniquement. Le site ne garantit : ni le nombre de musiciens contactés, ni la conclusion de contrats, ni la réussite des collaborations."
    },
    {
      question: "Jam Connexion intervient-il dans les contrats avec les musiciens ?",
      answer: "Non. Jam Connexion n'intervient en aucun cas dans les accords conclus entre l'établissement et les musiciens (cachets, horaires, déclarations, matériel, etc.)."
    },
    {
      question: "Comment voir les disponibilités d'un groupe et lui proposer une date ?",
      answer: "Sur la fiche d'un groupe ou projet qui partage ses disponibilités, cliquez sur « Consulter les disponibilités » : un calendrier sur 12 mois indique les dates disponibles (vert), indisponibles (rouge) ou non communiquées (gris), sans aucun détail sur ses autres engagements. Les dates que vous avez déjà proposées apparaissent en orange. Cliquez sur une date verte pour envoyer une proposition avec un message. Une proposition n'est pas une réservation : aucun concert, contrat ni paiement n'est créé automatiquement. Réservé aux établissements en essai ou abonnés."
    },
    {
      question: "Comment fonctionne l'Assistant GUSO ?",
      answer: "Sur un concert confirmé déclaré au GUSO, cliquez sur « Préparer les déclarations GUSO », cochez les musiciens qui joueront réellement (et ajoutez si besoin des artistes externes), puis « Demander les informations GUSO ». Chaque musicien PRO confirme lui-même la transmission de ses informations ; vous suivez l'avancement, consultez les informations transmises et pouvez imprimer un récapitulatif privé. Jam Connexion ne fait aucune déclaration : vous restez responsable de vos déclarations et cotisations sur guso.fr."
    },
    {
      question: "Je suis un festival, une association ou un organisateur d'événements : puis-je utiliser Jam Connexion ?",
      answer: "Oui. À l'inscription, cochez « Je suis un festival, une association ou un organisateur d'événements » et choisissez votre catégorie : votre espace et votre guide de démarrage sont adaptés. L'essai et l'abonnement sont les mêmes que pour un établissement. Vous n'avez pas besoin d'un lieu fixe : l'adresse de votre organisation reste masquée sauf si vous choisissez de l'afficher."
    },
    {
      question: "Comment préparer la programmation de mon festival ?",
      answer: "Dans l'onglet 🎪, créez la fiche de votre événement (nom, dates, lieu réel, scènes, styles), puis rattachez-y autant d'appels à candidatures que nécessaire : par journée, par scène ou par style, même plusieurs le même jour. Indiquez le nombre de places : vous pouvez accepter plusieurs artistes par appel, qui reste ouvert tant qu'il reste des places. La vue « Programmation » distingue les appels ouverts, les candidatures en cours de sélection et les prestations confirmées."
    },
    {
      question: "Quand ma programmation devient-elle publique ?",
      answer: "Uniquement quand vous cliquez sur « Publier la programmation ». Avant, les artistes retenus voient leur prestation dans leur planning mais rien n'apparaît publiquement. Après publication, elle figure dans l'agenda, les alertes locales des mélomanes et le mail du jeudi, au lieu réel de l'événement. Vous pouvez la masquer à nouveau à tout moment."
    },
    {
      question: "Puis-je obtenir la fiche technique d'un groupe ?",
      answer: "Oui. Depuis la fiche du groupe ou de la soirée, demandez la fiche technique : l'artiste reçoit votre demande et décide de vous l'envoyer ou non."
    },
    {
      question: "Comment fonctionne la messagerie interne ?",
      answer: "La messagerie interne permet d'échanger directement avec les musiciens via la plateforme. Les échanges doivent rester professionnels, respectueux et conformes à la loi. Tout abus peut entraîner la suppression de messages ou du compte."
    },
    {
      question: "Les messages sont-ils lus ou modérés ?",
      answer: "Les messages ne sont pas lus de manière systématique. Jam Connexion agit en qualité d'hébergeur et peut intervenir uniquement en cas de signalement ou d'abus avéré, conformément à la loi."
    },
    {
      question: "Puis-je signaler un comportement abusif ?",
      answer: "Oui. Tout message ou comportement abusif peut être signalé à l'adresse suivante : contactjamconnexion@gmail.com"
    },
    {
      question: "Que deviennent mes données personnelles ?",
      answer: "Les données personnelles sont traitées conformément au RGPD et à la Politique de confidentialité. Vous disposez de droits d'accès, de rectification, de suppression et d'opposition."
    },
    {
      question: "Que se passe-t-il si je ne respecte pas les règles ?",
      answer: "En cas de non-respect des CGU ou d'utilisation abusive de la plateforme, Jam Connexion se réserve le droit de : suspendre temporairement le compte, ou supprimer définitivement le compte établissement."
    },
    {
      question: "Qui puis-je contacter en cas de question ?",
      answer: "Pour toute question, assistance ou réclamation, vous pouvez contacter : contactjamconnexion@gmail.com"
    }
  ];

  const musicianFAQ = [
    {
      question: "L'inscription est-elle payante ?",
      answer: "Non. L'inscription et les fonctionnalités de base sont gratuites pour les musiciens. Un abonnement facultatif Musicien PRO (4,99 €/mois ou 49,90 €/an, avec 2 mois d'essai gratuit en mensuel ou 3 mois en annuel) donne accès à des outils professionnels : planning, comptabilité, factures et statistiques. Il est réservé aux personnes majeures."
    },
    {
      question: "Je suis DJ, animateur de bœuf / karaoké ou artiste de spectacle : comment être trouvé ?",
      answer: "Dans votre projet Solo, choisissez le type d'artiste (DJ…) et cochez « Animateur de bœuf », « Animateur karaoké » ou « Artiste de spectacle ». Les établissements vous trouvent alors grâce aux filtres correspondants et peuvent vous confier une soirée ou une série de soirées : vous recevez une invitation à accepter ou refuser."
    },
    {
      question: "Mes soirées apparaissent-elles dans mon planning et ma comptabilité ?",
      answer: "Oui. Toute soirée acceptée (concert, DJ, bœuf, karaoké, spectacle, y compris chaque date d'une série) est ajoutée automatiquement à votre planning avec son cachet. Avec Musicien PRO, elle apparaît aussi dans votre comptabilité (statut de paiement, dépôt de facture, exports CSV et ZIP) et dans vos statistiques."
    },
    {
      question: "Qu'est-ce que le bloc « Près de chez moi » et l'email du jeudi ?",
      answer: "Si votre profil est Musicien ou DJ, le bloc « Près de chez moi » (sous la carte) affiche les concerts, bœufs, spectacles et karaokés autour de vous, avec l'artiste et le prix d'entrée quand il est indiqué. Vous choisissez les types d'événements et le rayon (10, 30 ou 50 km). Chaque jeudi à 12h30, vous recevez aussi gratuitement par email les sorties du week-end proposées par les établissements inscrits sur Jam Connexion ; vous pouvez le désactiver dans vos paramètres."
    },
    {
      question: "Jam Connexion garantit-il des concerts ou des contrats ?",
      answer: "Non. Jam Connexion est une plateforme de mise en relation uniquement. Aucun concert, contrat ou rémunération n'est garanti."
    },
    {
      question: "Jam Connexion intervient-il dans les accords avec les établissements ?",
      answer: "Non. Jam Connexion n'intervient en aucun cas dans les accords conclus entre le musicien et l'établissement (cachet, horaires, déclarations, matériel, etc.)."
    },
    {
      question: "Puis-je montrer mes disponibilités aux établissements ?",
      answer: "Oui, si vous le souhaitez. Dans le planning de chaque groupe ou projet, son administrateur peut activer « Partager mes disponibilités avec les établissements » (désactivé par défaut) et marquer des dates « indispo ». Les établissements voient seulement si une date est libre ou non, jamais vos concerts, lieux ou cachets. Ils peuvent alors vous envoyer une proposition de prestation, que vous acceptez ou déclinez ; rien n'est réservé automatiquement."
    },
    {
      question: "Puis-je candidater aux festivals et associations ?",
      answer: "Oui. Dans « Trouver une scène », filtrez par organisateur (Festivals, Associations, Organisateurs d'événements) et par dates. Les fiches indiquent l'étiquette « Festival » ou « Association », l'événement, la scène, la durée, le nombre de places et la date limite. Vous candidatez comme pour un établissement, en votre nom ou au nom d'un groupe dont vous êtes l'administrateur. Les festivals peuvent aussi être affichés sur la carte avec Musicien PRO."
    },
    {
      question: "Qu'est-ce que l'Assistant GUSO ?",
      answer: "Dans votre profil, la rubrique privée « Informations administratives GUSO » (facultative) contient votre numéro GUSO salarié et les informations utiles à votre déclaration. Elle n'est jamais visible sur votre profil public. Lorsqu'un établissement vous déclare au GUSO, il peut vous demander ces informations : avec Musicien PRO, vous les vérifiez et confirmez vous-même leur transmission, pour cette seule prestation. Le numéro de Sécurité sociale et vos identifiants GUSO ne sont jamais demandés."
    },
    {
      question: "Suis-je obligé d'accepter toutes les demandes ?",
      answer: "Non. Vous êtes libre d'accepter ou de refuser toute proposition provenant d'un établissement."
    },
    {
      question: "Comment fonctionne la messagerie interne ?",
      answer: "La messagerie interne permet d'échanger directement avec les établissements via la plateforme. Les échanges doivent rester professionnels, respectueux et conformes à la loi."
    },
    {
      question: "Les messages sont-ils surveillés ou lus ?",
      answer: "Les messages ne sont pas lus de manière systématique. Jam Connexion agit en qualité d'hébergeur et peut intervenir uniquement en cas de signalement ou de contenu manifestement illicite."
    },
    {
      question: "Puis-je signaler un message ou un comportement abusif ?",
      answer: "Oui. Tout message ou comportement abusif peut être signalé à : contactjamconnexion@gmail.com"
    },
    {
      question: "Puis-je supprimer mon compte musicien ?",
      answer: "Oui. Vous pouvez demander la suppression de votre compte à tout moment. Certaines données peuvent être conservées temporairement pour des obligations légales."
    },
    {
      question: "Mes données personnelles sont-elles protégées ?",
      answer: "Oui. Vos données personnelles sont traitées conformément au RGPD et à la Politique de confidentialité de Jam Connexion. Vous disposez de droits d'accès, de rectification, de suppression et d'opposition."
    },
    {
      question: "Puis-je être exclu de la plateforme ?",
      answer: "Oui. En cas de non-respect des CGU, d'utilisation abusive de la messagerie ou de comportement illégal, Jam Connexion se réserve le droit de suspendre ou supprimer un compte musicien."
    },
    {
      question: "Jam Connexion est-il mon employeur ?",
      answer: "Non. Jam Connexion n'est ni employeur, ni producteur, ni organisateur. Le musicien reste totalement indépendant."
    },
    {
      question: "Qui contacter en cas de problème ou question ?",
      answer: "Pour toute question ou assistance, vous pouvez contacter : contactjamconnexion@gmail.com"
    }
  ];

  const melomaneFAQ = [
    {
      question: "L'inscription est-elle payante ?",
      answer: "Non. L'inscription et l'utilisation de Jam Connexion sont entièrement gratuites pour les mélomanes."
    },
    {
      question: "À quoi sert un compte mélomane ?",
      answer: "Le compte mélomane vous permet de découvrir les concerts à venir dans votre région, de recevoir des notifications sur les événements musicaux près de chez vous, et de suivre vos établissements et musiciens préférés."
    },
    {
      question: "Comment fonctionne le système d'alertes ?",
      answer: "Vous choisissez les types d'événements qui vous intéressent (concerts, bœufs, karaokés, spectacles), le rayon autour de votre ville (10, 30 ou 50 km) et la façon d'être prévenu (notification, email, ou les deux). Dès qu'un événement correspondant est ajouté dans votre rayon, vous êtes alerté avec un lien direct vers l'établissement. Vous pouvez tout désactiver à tout moment dans vos paramètres."
    },
    {
      question: "Qu'est-ce que l'email du jeudi ?",
      answer: "Chaque jeudi à 12h30, vous recevez gratuitement par email les sorties du week-end (concerts, bœufs, karaokés, spectacles) proposées par les établissements inscrits sur Jam Connexion autour de chez vous, avec l'artiste et le prix d'entrée quand il est indiqué. Vous pouvez le désactiver dans vos paramètres ou via le lien en bas de l'email."
    },
    {
      question: "Puis-je voir tous les concerts de ma région ?",
      answer: "Oui. Le bloc « Près de chez moi » affiche d'abord les événements de votre ville, puis ceux des alentours, et vous pouvez cocher les types d'événements à afficher (votre choix est mémorisé). La carte interactive permet aussi de rechercher une autre ville et de régler le rayon."
    },
    {
      question: "Mes données personnelles sont-elles protégées ?",
      answer: "Oui. Vos données personnelles sont traitées conformément au RGPD et à la Politique de confidentialité. Vous disposez de droits d'accès, de rectification, de suppression et d'opposition."
    },
    {
      question: "Puis-je contacter les établissements ou musiciens ?",
      answer: "Non. Le compte mélomane est conçu uniquement pour la découverte et la consultation des événements. Les échanges directs se font uniquement entre établissements et musiciens."
    },
    {
      question: "Comment mettre à jour mon profil mélomane ?",
      answer: "Vous pouvez modifier votre profil à tout moment depuis votre tableau de bord : changer votre ville, ajuster vos alertes (types, rayon, notification ou email), activer ou désactiver l'email du jeudi, mettre à jour vos styles musicaux préférés, etc."
    },
    {
      question: "Puis-je supprimer mon compte ?",
      answer: "Oui. Vous pouvez demander la suppression de votre compte à tout moment en nous contactant à contactjamconnexion@gmail.com"
    },
    {
      question: "Le service est-il vraiment gratuit ?",
      answer: "Oui, l'accès mélomane est et restera 100% gratuit. Seuls les établissements (et les musiciens qui choisissent l'option PRO facultative) paient un abonnement."
    },
    {
      question: "Qui contacter en cas de question ?",
      answer: "Pour toute question ou assistance, vous pouvez contacter : contactjamconnexion@gmail.com"
    }
  ];

  const currentFAQ = userType === 'venue' ? venueFAQ : (userType === 'musician' ? musicianFAQ : melomaneFAQ);

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 glassmorphism border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <Link to="/" className="flex items-center gap-2 hover:text-primary transition-colors">
              <ArrowLeft className="w-5 h-5" />
              <span>Retour</span>
            </Link>
            
            <h1 className="font-heading font-bold text-xl">FAQ - Foire Aux Questions</h1>
            
            <div className="w-20"></div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        {/* User Type Selector */}
        <div className="flex gap-4 mb-8 justify-center flex-wrap">
          <Button
            onClick={() => setUserType('venue')}
            variant={userType === 'venue' ? 'default' : 'outline'}
            className="rounded-full px-6"
          >
            🎪 Établissements
          </Button>
          <Button
            onClick={() => setUserType('musician')}
            variant={userType === 'musician' ? 'default' : 'outline'}
            className="rounded-full px-6"
          >
            🎸 Musiciens
          </Button>
          <Button
            onClick={() => setUserType('melomane')}
            variant={userType === 'melomane' ? 'default' : 'outline'}
            className="rounded-full px-6"
          >
            🎵 Mélomanes
          </Button>
        </div>

        {/* FAQ Title */}
        <div className="text-center mb-8">
          <h2 className="font-heading font-bold text-3xl mb-3">
            {userType === 'venue' ? 'FAQ - Établissements' : (userType === 'musician' ? 'FAQ - Musiciens' : 'FAQ - Mélomanes')}
          </h2>
          <p className="text-muted-foreground">
            Retrouvez les réponses aux questions les plus fréquentes
          </p>
        </div>

        {/* FAQ Items */}
        <div className="space-y-4">
          {currentFAQ.map((item, index) => (
            <div
              key={`faq-item-${index}`}
              className="glassmorphism rounded-xl border border-white/10 overflow-hidden transition-all hover:border-primary/30"
            >
              <button
                onClick={() => toggleSection(index)}
                className="w-full p-6 flex items-center justify-between text-left hover:bg-white/5 transition-colors"
              >
                <span className="font-semibold text-lg pr-4">
                  🔹 {item.question}
                </span>
                {openSection === index ? (
                  <ChevronUp className="w-5 h-5 flex-shrink-0 text-primary" />
                ) : (
                  <ChevronDown className="w-5 h-5 flex-shrink-0 text-muted-foreground" />
                )}
              </button>
              
              {openSection === index && (
                <div className="px-6 pb-6 text-muted-foreground leading-relaxed">
                  {item.answer}
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Contact Section */}
        <div className="mt-12 glassmorphism rounded-2xl p-8 text-center border border-primary/20">
          <h3 className="font-heading font-semibold text-xl mb-3">
            Vous avez d'autres questions ?
          </h3>
          <p className="text-muted-foreground mb-4">
            Notre équipe est là pour vous aider
          </p>
          <a 
            href="mailto:contactjamconnexion@gmail.com"
            className="inline-block px-6 py-3 bg-primary hover:bg-primary/90 rounded-full font-semibold transition-colors"
          >
            📧 Contactez-nous
          </a>
        </div>
      </main>
    </div>
  );
}
