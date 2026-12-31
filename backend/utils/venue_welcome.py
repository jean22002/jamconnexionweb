"""Build 267 — Email automatique de bienvenue des nouveaux établissements (une seule fois, après validation de l'email)."""
import logging

logger = logging.getLogger(__name__)

WELCOME_VIDEO_URL = "https://drive.google.com/file/d/1GuVxe8f0581eWzzJb3b-cqNtsU8Y3JaO/view?usp=share_link"
SUBJECT = "Bienvenue sur Jamconnexion – Ensemble, faisons vibrer votre établissement !"
DRIVE_URL = "https://drive.google.com/drive/folders/19_NwxSFrgd6eUBrmm2Gz9fv7wTxU7RQl"
CONTACT_EMAIL = "contactjamconnexion@gmail.com"
SITE_URL = "https://www.jamconnexion.com"
ASSETS_BASE = "https://jamconnexion.com"  # visuels servis depuis frontend/public/email

PINK = "#e91e8c"
VIOLET = "#a21caf"
CYAN = "#06b6d4"
DARK = "#0a0014"
TEXT = "#1f1a2e"
MUTED = "#5b5670"

_BIO = ("🎤 Notre scène vous attend !<br>Musiciens, chanteurs, DJ, artistes solo, duos, trios, groupes et autres "
        "formations musicales : retrouvez-nous sur Jamconnexion et postulez directement sur nos dates disponibles.<br>"
        "Inscription gratuite sur jamconnexion.com.")


def _h2(t: str) -> str:
    return f'<h2 style="margin:32px 0 12px;font-size:19px;line-height:1.35;color:{VIOLET};font-weight:700;">{t}</h2>'


def _p(t: str) -> str:
    return f'<p style="margin:0 0 14px;font-size:15px;line-height:1.65;color:{TEXT};">{t}</p>'


def _ul(items) -> str:
    li = "".join(f'<li style="margin:0 0 8px;">{i}</li>' for i in items)
    return f'<ul style="margin:0 0 16px;padding-left:22px;font-size:15px;line-height:1.6;color:{TEXT};">{li}</ul>'


def _button(label: str, url: str) -> str:
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" align="center" style="margin:22px auto;">'
            f'<tr><td align="center" bgcolor="{PINK}" style="border-radius:999px;">'
            f'<a href="{url}" target="_blank" class="btn" style="display:inline-block;padding:15px 30px;font-size:15px;'
            f'font-weight:700;color:#ffffff;text-decoration:none;border-radius:999px;letter-spacing:.3px;">{label}</a>'
            f'</td></tr></table>')


def _wrap(subject: str, preheader: str, body: str, logo: str) -> str:
    """Gabarit commun des emails de bienvenue (en-tête logo, corps, pied de page)."""
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>{subject}</title>
<style>
@media only screen and (max-width:620px){{
  .container{{width:100% !important;border-radius:0 !important;}}
  .pad{{padding:24px 18px !important;}}
  .btn{{padding:14px 18px !important;font-size:14px !important;}}
}}
</style></head>
<body style="margin:0;padding:0;background:#efeaf5;">
<div style="display:none;max-height:0;overflow:hidden;opacity:0;">{preheader}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#efeaf5;">
<tr><td align="center" style="padding:24px 10px;">
<table role="presentation" class="container" width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px;max-width:600px;background:#ffffff;border-radius:18px;overflow:hidden;font-family:Arial,Helvetica,sans-serif;">
<tr><td align="center" bgcolor="#0a0a0f" style="background:#0a0a0f;padding:8px 20px 0;border-bottom:4px solid {PINK};">
<a href="{SITE_URL}" target="_blank" style="text-decoration:none;"><img src="{logo}" width="300" alt="Jam Connexion – Plateforme Live Music" style="display:block;margin:0 auto;width:300px;max-width:100%;height:auto;border:0;font-size:24px;font-weight:800;color:#ffffff;"></a>
</td></tr>
<tr><td class="pad" style="padding:34px 36px 26px;">{body}</td></tr>
<tr><td style="padding:18px 36px 26px;background:#f7f4fb;border-top:1px solid #e7e0f0;">
<p style="margin:0;font-size:12px;line-height:1.6;color:{MUTED};"><strong>Merci de ne pas répondre à cet email.</strong> Pour toute question, contactez-nous par email : <a href="mailto:{CONTACT_EMAIL}" style="color:{VIOLET};">{CONTACT_EMAIL}</a>.</p>
</td></tr>
</table></td></tr></table></body></html>"""


_THURSDAY = ("<strong>Nouveau : une vitrine gratuite chaque semaine !</strong><br>"
             "Chaque jeudi à 12h30, les mélomanes et les musiciens de votre secteur reçoivent par email les sorties du week-end "
             "autour de chez eux, proposées par les établissements inscrits sur Jamconnexion : vos concerts, bœufs, karaokés et spectacles y apparaissent automatiquement.<br>"
             "Et dès que vous ajoutez un événement, les mélomanes situés à proximité (10 à 50 km) peuvent être alertés tout de suite.")
_VENUE_TOOLS = [
    "Confiez un bœuf, un karaoké ou un spectacle à un musicien inscrit : il reçoit votre proposition avec vos conditions (cachet, facture, GUSO, mode de paiement) et l’accepte en un clic.",
    "Proposez toute une série en une fois, par exemple tous les jeudis du mois.",
    "Candidatures centralisées : acceptez un artiste et le concert est créé, son planning et le vôtre sont mis à jour, et il est prévenu par notification et email.",
    "Comptabilité : cachets, factures des artistes et paiements validés au même endroit.",
    "Profil soigné : adresse localisée sur la carte, photo de profil et image de fond recadrées, galerie de plusieurs photos d’un coup.",
    "Itinéraire Google Maps et Waze en un clic sur votre fiche, pour les artistes comme pour le public.",
]


def build_html(assets_base: str) -> str:
    logo = f"{assets_base}/email/logo-jamconnexion.png"
    banner = f"{assets_base}/email/bandeau-jamconnexion.png"
    body = "".join([
        _p("Bonjour et bienvenue sur Jamconnexion ! 🎶"),
        _p("Votre inscription est désormais validée et nous sommes heureux de vous accueillir dans notre communauté dédiée à la musique live."),
        _p("Jamconnexion a été conçu pour vous aider à découvrir de nouveaux talents, simplifier votre programmation musicale, gagner du temps et développer votre communauté."),
        _h2("🎬 Vos premiers pas en vidéo"),
        _p("Avant tout, regardez notre courte vidéo de bienvenue : elle vous montre ce qu’il faut faire dans un premier temps pour bien démarrer avec votre établissement."),
        _button("▶️ REGARDER LA VIDÉO DE BIENVENUE", WELCOME_VIDEO_URL),
        _h2("🚀 Simplifiez progressivement la gestion de vos candidatures musicales"),
        _p("Vous recevez de nombreuses candidatures par email, Messenger, Instagram ou d’autres canaux de communication ?"),
        _p("Jamconnexion vous permet de centraliser progressivement toutes ces demandes depuis un seul espace, pour faciliter vos échanges avec les artistes et organiser votre programmation musicale."),
        _p("Pendant que notre communauté se développe, nous vous invitons à conserver vos canaux de recrutement habituels tout en encourageant les artistes à utiliser Jamconnexion."),
        _p("À terme, vous pourrez centraliser l’ensemble de vos candidatures sur la plateforme et ainsi désengorger votre boîte mail."),
        _h2("✉️ Vos événements dans l’email du jeudi"),
        f'<div style="margin:0 0 16px;padding:16px 18px;background:#f6f0fb;border-left:4px solid {CYAN};border-radius:10px;'
        f'font-size:15px;line-height:1.65;color:{TEXT};">{_THURSDAY}</div>',
        _p("<strong>Plus vous publiez de dates, plus vous apparaissez</strong> : pensez à renseigner votre adresse exacte et à publier vos événements quelques jours à l’avance."),
        _h2("🛠️ Vos nouveaux outils"),
        _ul(_VENUE_TOOLS),
        _h2("📢 Faites savoir que vous êtes sur Jamconnexion !"),
        _p("Nous vous recommandons d’ajouter dès maintenant une mention dans la biographie de vos réseaux sociaux."),
        _p("Voici un exemple prêt à copier :"),
        f'<div style="margin:0 0 16px;padding:16px 18px;background:#f6f0fb;border-left:4px solid {CYAN};border-radius:10px;'
        f'font-size:15px;line-height:1.65;color:{TEXT};">{_BIO}</div>',
        _h2("📈 Développez votre communauté"),
        _p("Pour profiter pleinement de Jamconnexion :"),
        _ul([
            "Complétez le profil de votre établissement.",
            "Publiez vos dates disponibles et vos prochains événements musicaux.",
            "Invitez les musiciens, DJ et autres artistes à rejoindre la plateforme.",
            "Encouragez vos clients et vos followers à suivre votre établissement sur Jamconnexion.",
            "Partagez votre programmation musicale sur vos réseaux sociaux.",
            "Invitez les artistes qui se produisent chez vous à partager leurs événements auprès de leur propre communauté.",
        ]),
        _h2("🎁 Votre kit de communication gratuit"),
        _p("Pour vous accompagner, nous mettons gratuitement à votre disposition des supports de communication :"),
        _ul([
            "Des affiches adaptées à différents univers musicaux.",
            "Des visuels prêts à publier sur vos réseaux sociaux.",
            "Un bandeau Jamconnexion au format PNG transparent, à superposer sur vos photos de profil.",
        ]),
        _button("👉 ACCÉDEZ À VOTRE KIT DE COMMUNICATION GRATUIT", DRIVE_URL),
        _p("Choisissez et téléchargez librement les visuels qui correspondent à l’identité musicale de votre établissement."),
        _h2("📸 Personnalisez votre photo de profil !"),
        _p("Affichez votre appartenance à la communauté Jamconnexion en ajoutant notre bandeau promotionnel à votre photo de profil Facebook ou Instagram."),
        f'<div style="margin:18px 0 20px;text-align:center;">'
        f'<a href="{DRIVE_URL}" target="_blank" style="text-decoration:none;">'
        f'<img src="{banner}" width="520" alt="Bandeau Jam Connexion – Plate-forme Live Music – Inscrit toi gratuitement – Joue ici • Vibre ici" '
        f'style="display:block;margin:0 auto;width:100%;max-width:520px;height:auto;border:0;outline:none;font-size:15px;color:{VIOLET};font-weight:700;"></a></div>',
        _p("Vous ne savez pas comment réaliser ce photomontage ?"),
        _p("<strong>Notre équipe s’en occupe gratuitement pour vous !</strong>"),
        _p("Envoyez-nous simplement votre photo de profil ou le logo de votre établissement à :"),
        _p(f'<a href="mailto:{CONTACT_EMAIL}" style="color:{PINK};font-weight:700;text-decoration:none;">{CONTACT_EMAIL}</a>'),
        _p("Nous réaliserons le photomontage et vous renverrons votre image personnalisée, prête à être utilisée sur vos réseaux sociaux."),
        _h2("🤝 Construisons ensemble l’avenir de la musique live"),
        _p("Jamconnexion est une communauté qui grandit grâce à vous, aux musiciens, aux DJ, aux artistes et aux passionnés de musique."),
        _p("Chaque partage, chaque inscription et chaque nouveau follower contribue à développer les opportunités musicales pour tous."),
        _p("Ensemble, construisons un réseau qui vous permettra progressivement de bénéficier de :"),
        _ul(["Moins d’emails à gérer.", "Moins de temps perdu.", "Plus de visibilité.", "Plus de talents à découvrir.",
             "Plus de rencontres musicales.", "Plus de musique live !"]),
        _p("Merci de faire partie de cette aventure."),
        f'<p style="margin:24px 0 4px;font-size:17px;font-weight:800;color:{PINK};">Jam Connexion</p>'
        f'<p style="margin:0 0 2px;font-size:13px;letter-spacing:2px;text-transform:uppercase;color:{MUTED};">Plateforme Live Music</p>'
        f'<p style="margin:0 0 18px;font-size:15px;font-weight:700;color:{CYAN};">Joue ici. Vibre ici.</p>',
        _p("À très bientôt,<br><strong>L’équipe Jamconnexion</strong>"),
        _p(f'🌐 <a href="{SITE_URL}" style="color:{VIOLET};text-decoration:none;">https://www.jamconnexion.com</a><br>'
           f'📧 <a href="mailto:{CONTACT_EMAIL}" style="color:{VIOLET};text-decoration:none;">{CONTACT_EMAIL}</a>'),
    ])
    return _wrap(SUBJECT, "Votre inscription est validée : votre kit de communication gratuit vous attend.", body, logo)


def build_text() -> str:
    return f"""{SUBJECT}

Bonjour et bienvenue sur Jamconnexion ! 🎶

Votre inscription est désormais validée et nous sommes heureux de vous accueillir dans notre communauté dédiée à la musique live.

Jamconnexion a été conçu pour vous aider à découvrir de nouveaux talents, simplifier votre programmation musicale, gagner du temps et développer votre communauté.

🎬 VOS PREMIERS PAS EN VIDÉO
Avant tout, regardez notre courte vidéo de bienvenue : elle vous montre ce qu’il faut faire dans un premier temps pour bien démarrer avec votre établissement.
{WELCOME_VIDEO_URL}

🚀 SIMPLIFIEZ PROGRESSIVEMENT LA GESTION DE VOS CANDIDATURES MUSICALES
Vous recevez de nombreuses candidatures par email, Messenger, Instagram ou d’autres canaux de communication ?
Jamconnexion vous permet de centraliser progressivement toutes ces demandes depuis un seul espace, pour faciliter vos échanges avec les artistes et organiser votre programmation musicale.
Pendant que notre communauté se développe, nous vous invitons à conserver vos canaux de recrutement habituels tout en encourageant les artistes à utiliser Jamconnexion.
À terme, vous pourrez centraliser l’ensemble de vos candidatures sur la plateforme et ainsi désengorger votre boîte mail.

✉️ VOS ÉVÉNEMENTS DANS L’EMAIL DU JEUDI
{_THURSDAY.replace("<strong>", "").replace("</strong>", "").replace("<br>", chr(10))}
Plus vous publiez de dates, plus vous apparaissez : pensez à renseigner votre adresse exacte et à publier vos événements quelques jours à l’avance.

🛠️ VOS NOUVEAUX OUTILS
{chr(10).join("- " + t for t in _VENUE_TOOLS)}

📢 FAITES SAVOIR QUE VOUS ÊTES SUR JAMCONNEXION !
Nous vous recommandons d’ajouter dès maintenant une mention dans la biographie de vos réseaux sociaux.
Voici un exemple prêt à copier :
🎤 Notre scène vous attend !
Musiciens, chanteurs, DJ, artistes solo, duos, trios, groupes et autres formations musicales : retrouvez-nous sur Jamconnexion et postulez directement sur nos dates disponibles.
Inscription gratuite sur jamconnexion.com.

📈 DÉVELOPPEZ VOTRE COMMUNAUTÉ
Pour profiter pleinement de Jamconnexion :
- Complétez le profil de votre établissement.
- Publiez vos dates disponibles et vos prochains événements musicaux.
- Invitez les musiciens, DJ et autres artistes à rejoindre la plateforme.
- Encouragez vos clients et vos followers à suivre votre établissement sur Jamconnexion.
- Partagez votre programmation musicale sur vos réseaux sociaux.
- Invitez les artistes qui se produisent chez vous à partager leurs événements auprès de leur propre communauté.

🎁 VOTRE KIT DE COMMUNICATION GRATUIT
Pour vous accompagner, nous mettons gratuitement à votre disposition des supports de communication :
- Des affiches adaptées à différents univers musicaux.
- Des visuels prêts à publier sur vos réseaux sociaux.
- Un bandeau Jamconnexion au format PNG transparent, à superposer sur vos photos de profil.

👉 ACCÉDEZ À VOTRE KIT DE COMMUNICATION GRATUIT :
{DRIVE_URL}

Choisissez et téléchargez librement les visuels qui correspondent à l’identité musicale de votre établissement.

📸 PERSONNALISEZ VOTRE PHOTO DE PROFIL !
Affichez votre appartenance à la communauté Jamconnexion en ajoutant notre bandeau promotionnel à votre photo de profil Facebook ou Instagram.
(Bandeau disponible dans le kit : {DRIVE_URL})

Vous ne savez pas comment réaliser ce photomontage ?
Notre équipe s’en occupe gratuitement pour vous !
Envoyez-nous simplement votre photo de profil ou le logo de votre établissement à :
{CONTACT_EMAIL}
Nous réaliserons le photomontage et vous renverrons votre image personnalisée, prête à être utilisée sur vos réseaux sociaux.

🤝 CONSTRUISONS ENSEMBLE L’AVENIR DE LA MUSIQUE LIVE
Jamconnexion est une communauté qui grandit grâce à vous, aux musiciens, aux DJ, aux artistes et aux passionnés de musique.
Chaque partage, chaque inscription et chaque nouveau follower contribue à développer les opportunités musicales pour tous.
Ensemble, construisons un réseau qui vous permettra progressivement de bénéficier de :
- Moins d’emails à gérer.
- Moins de temps perdu.
- Plus de visibilité.
- Plus de talents à découvrir.
- Plus de rencontres musicales.
- Plus de musique live !

Merci de faire partie de cette aventure.

Jam Connexion
Plateforme Live Music
Joue ici. Vibre ici.

À très bientôt,
L’équipe Jamconnexion
🌐 {SITE_URL}
📧 {CONTACT_EMAIL}

---
Cet email est envoyé automatiquement. Merci de ne pas y répondre directement. Pour toute question ou demande d’assistance, contactez-nous à {CONTACT_EMAIL}.
"""
