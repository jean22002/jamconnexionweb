// Build 326b — mention RGPD de l'Assistant GUSO (CGU + politiques de confidentialité musicien / établissement)
export const GusoLegalText = ({ testId = 'legal-guso', titleClass = 'font-semibold' }) => (
  <div className="space-y-2" data-testid={testId}>
    <p className={titleClass}>Assistant GUSO</p>
    <p>L'Assistant GUSO, réservé aux musiciens Musicien PRO et aux établissements en essai ou abonnés, aide un établissement employeur à recueillir les informations nécessaires à la déclaration GUSO d'un artiste. Jam Connexion n'effectue aucune déclaration auprès du GUSO : l'établissement reste seul responsable de ses déclarations et du paiement des cotisations.</p>
    <p>Données concernées : nom, nom de naissance, prénom, sexe (facultatif), numéro GUSO salarié, date et lieu de naissance, nationalité (facultative), adresse postale et emploi. Le numéro de Sécurité sociale et les identifiants GUSO ne sont jamais demandés.</p>
    <p>Ces informations sont facultatives, chiffrées, stockées séparément du profil public, et jamais affichées sur le profil, dans les recherches, les emails ou les notifications. Elles ne sont transmises qu'à l'établissement employeur concerné, pour une prestation précise, après confirmation de chaque musicien.</p>
    <p>Base juridique : ce traitement est nécessaire à l'exécution du service demandé par le musicien et au respect des obligations déclaratives de l'établissement employeur.</p>
    <p>L'établissement y a accès jusqu'à 12 mois après la date du concert ; ensuite seule une trace de la transmission (date, statut) est conservée. L'accès est retiré si le concert est annulé ou si l'artiste est retiré de la prestation. Les consultations et transmissions sont enregistrées sans les données elles-mêmes.</p>
    <p>Le musicien peut modifier ou supprimer sa rubrique à tout moment ; les informations déjà transmises restent accessibles à l'établissement jusqu'à la fin de la durée prévue. Droits d'accès, de rectification, d'effacement, de limitation et d'opposition : contactjamconnexion@gmail.com.</p>
  </div>
);
