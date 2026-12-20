"""Build 268 — Emails de bienvenue par catégorie (établissement, artiste, mélomane) : envoi unique après validation de l'email."""
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from utils.email import send_email, SENDER_EMAIL
from utils import venue_welcome as venue
from utils.venue_welcome import _h2, _p, _ul, _wrap, ASSETS_BASE, CONTACT_EMAIL, SITE_URL, PINK, VIOLET, CYAN, MUTED, TEXT

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 5
MUSICIAN_SUBJECT = "Bienvenue sur Jamconnexion – Votre prochaine scène vous attend !"
MELOMANE_SUBJECT = "Bienvenue sur Jamconnexion – Vivez la musique live autrement !"


def _quote(html: str) -> str:
    return (f'<div style="margin:0 0 16px;padding:16px 18px;background:#f6f0fb;border-left:4px solid {CYAN};'
            f'border-radius:10px;font-size:15px;line-height:1.65;color:{TEXT};">{html}</div>')


def _signature() -> str:
    return (f'<p style="margin:24px 0 4px;font-size:17px;font-weight:800;color:{PINK};">Jam Connexion</p>'
            f'<p style="margin:0 0 2px;font-size:13px;letter-spacing:2px;text-transform:uppercase;color:{MUTED};">Plateforme Live Music</p>'
            f'<p style="margin:0 0 18px;font-size:15px;font-weight:700;color:{CYAN};">Joue ici. Vibre ici.</p>'
            + _p("À très bientôt,<br><strong>L’équipe Jamconnexion</strong>")
            + _p(f'🌐 <a href="{SITE_URL}" style="color:{VIOLET};text-decoration:none;">https://www.jamconnexion.com</a><br>'
                 f'📧 <a href="mailto:{CONTACT_EMAIL}" style="color:{VIOLET};text-decoration:none;">{CONTACT_EMAIL}</a>'))


_TEXT_SIGNATURE = f"""Jam Connexion
Plateforme Live Music
Joue ici. Vibre ici.

À très bientôt,
L’équipe Jamconnexion
🌐 {SITE_URL}
📧 {CONTACT_EMAIL}

---
Cet email est envoyé automatiquement. Merci de ne pas y répondre directement. Pour toute question ou demande d’assistance, contactez-nous à {CONTACT_EMAIL}.
"""

# Contenu structuré : ("p", texte) | ("h2", titre) | ("ul", [items]) | ("quote", [lignes])
MUSICIAN_CONTENT = [
    ("p", "Bonjour et bienvenue sur Jamconnexion ! 🎶"),
    ("p", "Votre inscription est désormais validée et nous sommes heureux de vous accueillir dans notre communauté dédiée à la musique live."),
    ("p", "Que vous soyez musicien, chanteur, DJ, artiste solo, duo, trio, groupe ou autre formation musicale, Jamconnexion a été conçu pour vous aider à trouver de nouvelles opportunités, à développer votre visibilité et à rencontrer votre public."),
    ("h2", "🎸 Votre talent mérite une scène !"),
    ("p", "Jamconnexion vous permet de découvrir des établissements, de consulter leurs dates disponibles et de postuler directement auprès d’eux."),
    ("p", "Notre ambition est de simplifier progressivement vos démarches, de réduire les recherches interminables et les multiples emails envoyés aux établissements, pour vous permettre de consacrer davantage de temps à votre passion : la musique."),
    ("h2", "✉️ Chaque jeudi, les sorties du week-end près de chez vous"),
    ("quote", ["<strong>Nouveau : l’email du jeudi !</strong>",
               "Chaque jeudi à 12h30, recevez gratuitement les concerts, bœufs, karaokés et spectacles du week-end autour de votre ville, proposés par les établissements inscrits sur Jamconnexion.",
               "Idéal pour repérer les scènes ouvertes, aller écouter les autres artistes et rencontrer les établissements qui programment près de chez vous."]),
    ("p", "Pensez à indiquer votre ville dans votre profil pour le recevoir. Vous pouvez l’activer ou l’arrêter à tout moment dans Mon Profil › Paramètres."),
    ("h2", "🛠️ Vos outils sur Jamconnexion"),
    ("ul", ["<strong>Près de chez moi</strong> : les prochains événements à 10, 30 ou 50 km, dès votre tableau de bord.",
            "<strong>Animateur de bœuf, animateur karaoké ou artiste de spectacle</strong> : activez ces options sur votre projet Solo pour que les établissements vous proposent directement des dates, même une série complète (par exemple tous les jeudis du mois).",
            "Acceptez ou refusez une proposition en un clic, retrouvez les conditions (cachet, facture, GUSO) et déposez votre facture en ligne.",
            "Candidatures suivies de bout en bout : notification et email dès qu’un établissement vous répond, concert ajouté automatiquement à votre planning.",
            "La veille de chaque concert : un rappel avec l’adresse, l’itinéraire Google Maps / Waze et la météo prévue.",
            "Mode « En déplacement » : en tournée ou en vacances, voyez les scènes de la ville où vous êtes.",
            "Groupes : seul le créateur administre le groupe et ses candidatures, les membres rejoignent avec un code d’invitation."]),
    ("h2", "🚀 Faites la différence avec votre profil artistique"),
    ("p", "Pour augmenter vos chances d’être sélectionné par les établissements :"),
    ("ul", ["Complétez soigneusement votre profil artistique.", "Ajoutez des photos de qualité.",
            "Présentez votre univers musical et votre expérience.", "Consultez régulièrement les dates disponibles.",
            "Postulez auprès des établissements correspondant à votre univers musical.", "Maintenez votre profil à jour."]),
    ("p", "Votre profil est votre carte de visite artistique. Donnez envie aux établissements de vous découvrir et de vous programmer !"),
    ("h2", "🎵 Rencontrez d’autres artistes et créez de nouvelles opportunités"),
    ("p", "Des musiciens, chanteurs, DJ, groupes et autres artistes sont également inscrits sur Jamconnexion."),
    ("p", "Profitez de cette communauté pour découvrir de nouveaux talents, échanger et créer de nouvelles opportunités musicales."),
    ("ul", ["Rencontrez d’autres musiciens.", "Développez votre réseau artistique.", "Créez de nouvelles collaborations musicales.",
            "Rencontrez de futurs partenaires pour former un groupe.", "Organisez des plateaux musicaux réunissant plusieurs artistes.",
            "Imaginez des soirées musicales communes.", "Partagez vos expériences et vos opportunités."]),
    ("p", "Les rencontres musicales sont souvent à l’origine de belles aventures artistiques."),
    ("p", "Jamconnexion, c’est aussi un espace pour créer des liens entre passionnés de musique."),
    ("h2", "📢 Faites savoir que vous êtes sur Jamconnexion !"),
    ("p", "Ajoutez une mention dans la biographie de vos réseaux sociaux pour inviter votre communauté à vous retrouver sur la plateforme."),
    ("p", "Voici un exemple prêt à copier et à adapter à votre formation musicale :"),
    ("quote", ["🎶 Retrouvez-moi sur Jamconnexion !", "Suivez mon profil artistique, découvrez mes prochaines dates et venez vibrer avec moi.",
               "Inscription gratuite sur jamconnexion.com."]),
    ("h2", "❤️ Développez votre communauté de fans"),
    ("p", "Invitez vos fans, vos amis, vos followers et les personnes qui viennent vous voir jouer à vous suivre sur Jamconnexion."),
    ("p", "Ils pourront ainsi retrouver votre actualité musicale et découvrir vos prochains événements."),
    ("p", "Partagez régulièrement votre profil Jamconnexion sur Facebook, Instagram et vos autres réseaux sociaux pour développer votre visibilité."),
    ("h2", "🤝 Invitez les établissements dans lesquels vous jouez"),
    ("p", "Vous vous produisez régulièrement dans des bars, pubs, restaurants, hôtels, clubs, salles de concert, festivals ou autres lieux proposant des événements musicaux ?"),
    ("p", "Parlez-leur de Jamconnexion et invitez-les à rejoindre la plateforme !"),
    ("p", "Ils pourront ainsi simplifier leur programmation musicale, centraliser progressivement leurs candidatures artistiques et développer leur propre communauté."),
    ("p", "Plus les établissements seront nombreux sur Jamconnexion, plus les opportunités de jouer pourront se multiplier pour vous et pour l’ensemble des artistes."),
    ("h2", "🎤 Invitez également les artistes de votre entourage"),
    ("p", "Vous connaissez d’autres musiciens, chanteurs, DJ, groupes ou formations musicales ?"),
    ("p", "Invitez-les à rejoindre gratuitement Jamconnexion."),
    ("p", "Ensemble, vous pourrez développer votre réseau, favoriser les collaborations, organiser des événements communs et contribuer à dynamiser la scène musicale locale."),
    ("h2", "🌍 Construisons ensemble l’avenir de la musique live"),
    ("p", "Jamconnexion est une communauté qui grandit grâce à vous, aux établissements, aux artistes et aux passionnés de musique."),
    ("p", "Chaque inscription, chaque partage, chaque rencontre et chaque nouveau follower contribue au développement de nouvelles opportunités musicales."),
    ("p", "Ensemble, construisons un réseau pour :"),
    ("ul", ["Plus de dates.", "Plus de scènes.", "Plus de visibilité.", "Plus de rencontres.",
            "Plus de collaborations artistiques.", "Plus de public.", "Plus de musique live !"]),
    ("p", "Votre prochaine scène, votre prochaine collaboration ou votre prochaine rencontre musicale vous attend peut-être déjà sur Jamconnexion."),
    ("p", "Merci de faire partie de cette aventure !"),
]

MELOMANE_CONTENT = [
    ("p", "Bonjour et bienvenue sur Jamconnexion ! 🎶"),
    ("p", "Votre inscription est désormais validée et nous sommes heureux de vous accueillir dans notre communauté de passionnés de musique."),
    ("p", "Vous aimez découvrir de nouveaux talents, assister à des événements musicaux, vibrer devant une scène ou simplement partager de bons moments entre amis ?"),
    ("p", "<strong>Jamconnexion est fait pour vous !</strong>"),
    ("h2", "🎸 Découvrez de nouveaux talents"),
    ("p", "Explorez les profils des musiciens, chanteurs, DJ, groupes et autres formations musicales présents sur Jamconnexion."),
    ("p", "Découvrez de nouveaux univers musicaux, suivez vos artistes préférés et retrouvez leurs prochaines dates."),
    ("p", "Votre prochain coup de cœur musical vous attend peut-être déjà sur Jamconnexion !"),
    ("h2", "✉️ Chaque jeudi, vos sorties du week-end"),
    ("quote", ["<strong>Nouveau : l’email du jeudi !</strong>",
               "Chaque jeudi à 12h30, recevez gratuitement la liste des concerts, bœufs, karaokés et spectacles du week-end autour de chez vous, proposés par les établissements inscrits sur Jamconnexion.",
               "Plus besoin de chercher : votre programme du week-end arrive directement dans votre boîte mail."]),
    ("p", "Vous pouvez l’activer ou l’arrêter à tout moment dans Paramètres."),
    ("h2", "🔔 Ne manquez plus aucun événement près de chez vous"),
    ("ul", ["<strong>Près de chez moi</strong> : dès votre tableau de bord, les prochains événements de votre ville puis des alentours, à 10, 30 ou 50 km.",
            "<strong>Alertes</strong> : soyez prévenu dès qu’un concert, un bœuf, un karaoké ou un spectacle est ajouté près de chez vous, par notification et/ou par email.",
            "Choisissez vos types de sorties préférés et votre rayon dans Paramètres › Alertes près de chez moi.",
            "Sur chaque fiche d’établissement, l’itinéraire en un clic avec Google Maps ou Waze."]),
    ("h2", "📍 Découvrez les lieux qui font vivre la musique"),
    ("p", "Bars, pubs, restaurants, hôtels, clubs, salles de concert et autres établissements participent à la vie musicale."),
    ("p", "Découvrez ces lieux, suivez vos établissements préférés et consultez leurs prochains événements musicaux."),
    ("p", "Que vous soyez passionné de rock, de jazz, de blues, de métal, de pop, de musique électronique ou de tout autre univers musical, partez à la découverte de nouvelles expériences."),
    ("h2", "❤️ Soutenez vos artistes préférés"),
    ("p", "Les artistes ont besoin de leur public pour faire vivre leur passion."),
    ("p", "Vous pouvez contribuer à leur développement simplement en :"),
    ("ul", ["Suivant leur profil sur Jamconnexion.", "Assistant à leurs événements musicaux.",
            "Partageant leurs prochaines dates avec vos amis.", "Faisant découvrir leurs talents à votre entourage.",
            "Encourageant les établissements qui soutiennent la musique live."]),
    ("p", "Chaque nouveau follower, chaque partage et chaque présence dans le public comptent."),
    ("h2", "🎉 Partagez de bons moments entre amis"),
    ("p", "Une soirée musicale est encore meilleure lorsqu’elle est partagée !"),
    ("p", "Découvrez les prochains événements, invitez vos amis à vous accompagner et profitez ensemble de moments inoubliables autour de la musique."),
    ("p", "Faites de Jamconnexion votre nouveau réflexe lorsque vous recherchez une sortie musicale."),
    ("h2", "📢 Invitez vos amis à rejoindre Jamconnexion"),
    ("p", "Vous connaissez d’autres passionnés de musique ?"),
    ("p", "Invitez-les à rejoindre gratuitement notre communauté."),
    ("p", "Vous pouvez également parler de Jamconnexion aux musiciens, DJ, groupes et établissements que vous connaissez."),
    ("p", "Plus notre communauté grandira, plus vous pourrez découvrir de nouveaux talents, de nouveaux lieux et de nouveaux événements musicaux."),
    ("h2", "🌍 Ensemble, faisons vivre la musique live"),
    ("p", "Jamconnexion est bien plus qu’une plateforme : c’est une communauté qui rassemble les artistes, les établissements et les amoureux de la musique."),
    ("p", "En tant que mélomane, vous êtes un acteur essentiel de cette aventure."),
    ("p", "Sans public, la musique live ne serait pas la même."),
    ("p", "Ensemble, construisons un réseau pour :"),
    ("ul", ["Plus de découvertes musicales.", "Plus de sorties entre amis.", "Plus de rencontres.", "Plus de soutien aux artistes.",
            "Plus d’événements musicaux.", "Plus d’émotions.", "Plus de musique live !"]),
    ("p", "<strong>La musique se joue, se partage et surtout, se vit !</strong>"),
    ("p", "Merci de faire partie de cette aventure."),
]


def _render_html(content) -> str:
    out = []
    for kind, value in content:
        if kind == "p":
            out.append(_p(value))
        elif kind == "h2":
            out.append(_h2(value))
        elif kind == "ul":
            out.append(_ul(value))
        else:
            out.append(_quote("<br>".join(value)))
    return "".join(out) + _signature()


def _plain(t: str) -> str:
    return t.replace("<strong>", "").replace("</strong>", "")


def _render_text(subject: str, content) -> str:
    out = [subject, ""]
    for kind, value in content:
        plain = _plain(value) if isinstance(value, str) else [_plain(v) for v in value]
        if kind == "p":
            out += [plain, ""]
        elif kind == "h2":
            out += [plain.upper(), ""]
        elif kind == "ul":
            out += [f"- {i}" for i in plain] + [""]
        else:
            out += plain + [""]
    return "\n".join(out) + "\n" + _TEXT_SIGNATURE


def build_musician_html(assets_base: str) -> str:
    return _wrap(MUSICIAN_SUBJECT, "Votre inscription est validée : votre prochaine scène vous attend sur Jamconnexion.",
                 _render_html(MUSICIAN_CONTENT), f"{assets_base}/email/logo-jamconnexion.png")


def build_melomane_html(assets_base: str) -> str:
    return _wrap(MELOMANE_SUBJECT, "Votre inscription est validée : découvrez les artistes et les lieux de musique live près de chez vous.",
                 _render_html(MELOMANE_CONTENT), f"{assets_base}/email/logo-jamconnexion.png")


# rôle → (objet, HTML, texte). Les champs Mongo suivent le préfixe « <rôle>_welcome_ ».
TEMPLATES = {
    "venue": (venue.SUBJECT, venue.build_html, venue.build_text),
    "musician": (MUSICIAN_SUBJECT, build_musician_html, lambda: _render_text(MUSICIAN_SUBJECT, MUSICIAN_CONTENT)),
    "melomane": (MELOMANE_SUBJECT, build_melomane_html, lambda: _render_text(MELOMANE_SUBJECT, MELOMANE_CONTENT)),
}


def eligibility_field(role: str) -> Optional[str]:
    return f"{role}_welcome_eligible" if role in TEMPLATES else None


async def send_welcome(db, user_id: str, role: str, assets_base: Optional[str] = None) -> str:
    """Réserve l'envoi de façon atomique (anti-doublon), envoie le modèle du rôle, puis enregistre le résultat."""
    if role not in TEMPLATES:
        return "skipped"
    f = f"{role}_welcome"
    now = datetime.now(timezone.utc)
    user = await db.users.find_one_and_update(
        {
            "id": user_id, "role": role, "email_verified": True, f"{f}_eligible": True,
            f"{f}_status": {"$nin": ["sent", "sending"]},
            "$or": [{f"{f}_attempts": {"$exists": False}}, {f"{f}_attempts": {"$lt": MAX_ATTEMPTS}}],
        },
        {"$set": {f"{f}_status": "sending", f"{f}_sending_at": now.isoformat()}, "$inc": {f"{f}_attempts": 1}},
        projection={"_id": 0, "id": 1, "email": 1, f"{f}_attempts": 1},
        return_document=True,
    )
    if not user:
        return "skipped"
    subject, html_builder, text_builder = TEMPLATES[role]
    ok = False
    try:
        ok = await send_email(
            to_email=user["email"],
            subject=subject,
            html_content=html_builder(assets_base or ASSETS_BASE),
            text=text_builder(),
            from_email=f"Jam Connexion <{SENDER_EMAIL}>",
            idempotency_key=f"{role}-welcome-{user_id}",
        )
    except Exception as e:
        logger.error(f"Welcome email error ({role}) for {user_id}: {e}")
    status = "sent" if ok else "failed"
    update = {f"{f}_status": status}
    if ok:
        update[f"{f}_sent_at"] = datetime.now(timezone.utc).isoformat()
    await db.users.update_one({"id": user_id}, {"$set": update})
    logger.info(f"Welcome email ({role}) {status} for {user_id} (attempt {user.get(f'{f}_attempts')})")
    return status


async def retry_welcomes(db) -> int:
    """Nouvelles tentatives (échecs ou envois interrompus) pour les trois catégories — tâche horaire."""
    stale = (datetime.now(timezone.utc) - timedelta(minutes=30)).isoformat()
    count = 0
    for role in TEMPLATES:
        f = f"{role}_welcome"
        await db.users.update_many(
            {f"{f}_status": "sending", f"{f}_sending_at": {"$lt": stale}},
            {"$set": {f"{f}_status": "failed"}},
        )
        async for u in db.users.find(
            {"role": role, "email_verified": True, f"{f}_eligible": True, f"{f}_status": {"$nin": ["sent", "sending"]},
             "$or": [{f"{f}_attempts": {"$exists": False}}, {f"{f}_attempts": {"$lt": MAX_ATTEMPTS}}]},
            {"_id": 0, "id": 1},
        ).limit(50):
            if await send_welcome(db, u["id"], role) == "sent":
                count += 1
    return count
