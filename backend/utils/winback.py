"""Build 320zl — fin d'essai établissement (suspension) et relances « revenez » : 2 maximum, à 2 mois d'intervalle."""
import hashlib
import hmac
import logging
import os
from datetime import datetime, timezone, timedelta

logger = logging.getLogger(__name__)
MAX_SENDS = 2
INTERVAL = timedelta(days=60)
GRACE = timedelta(hours=20)  # « le lendemain » de la fin


def _dt(v):
    if not v:
        return None
    d = v if isinstance(v, datetime) else datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def optout_token(user_id: str) -> str:
    key = os.environ["JWT_SECRET"].encode()
    return hmac.new(key, f"winback:{user_id}".encode(), hashlib.sha256).hexdigest()[:32]


def _app_url() -> str:
    return os.environ["APP_URL"].rstrip("/")


def _optout_url(user_id: str) -> str:
    return f"{_app_url()}/api/email/winback-optout?u={user_id}&t={optout_token(user_id)}"


async def expire_venue_trials(db) -> int:
    """Passe en « expired » les établissements dont l'essai d'inscription est terminé, sans attendre leur connexion."""
    now = datetime.now(timezone.utc).isoformat()
    q = {"role": "venue", "subscription_status": "trial", "has_active_subscription": {"$ne": True}, "trial_end": {"$ne": None, "$lt": now},
         "is_test_account": {"$ne": True}}
    ids = [u["id"] async for u in db.users.find(q, {"_id": 0, "id": 1})]
    if ids:
        await db.users.update_many({"id": {"$in": ids}}, {"$set": {"subscription_status": "expired", "trial_expired_at": now}})
        await db.venues.update_many({"user_id": {"$in": ids}}, {"$set": {"subscription_status": "expired"}})
    return len(ids)


def _due(u: dict, end, now) -> bool:
    count = u.get("winback_sent_count") or 0
    if u.get("winback_opt_out") or count >= MAX_SENDS or not end or end > now - GRACE:
        return False
    last = _dt(u.get("winback_last_sent"))
    return count == 0 or (last and last <= now - INTERVAL)


def _venue_html(name: str, second: bool, yearly_bonus: bool, user_id: str) -> str:
    bonus = "<p>🎁 Bonus : choisissez l'abonnement <strong>annuel</strong> et profitez d'<strong>1 mois gratuit</strong> avant le premier paiement.</p>" if yearly_bonus else ""
    intro = "On ne vous a pas oublié !" if second else "Votre période d'essai sur Jam Connexion est terminée."
    return f"""
<p>Bonjour {name or ''},</p>
<p>{intro} Votre fiche n'apparaît plus sur la carte et les musiciens de votre région ne peuvent plus vous trouver.</p>
<p>Réactivez votre établissement pour retrouver votre visibilité, vos candidatures et votre planning : vos données sont conservées.</p>
{bonus}
<p><a href="{_app_url()}/tarifs" style="background:#d946ef;color:#fff;padding:10px 18px;border-radius:999px;text-decoration:none">Réactiver mon établissement</a></p>
<p>À très vite sur scène 🎶<br/>L'équipe Jam Connexion</p>
<p style="font-size:11px;color:#888">Vous ne recevrez pas plus de {MAX_SENDS} rappels. <a href="{_optout_url(user_id)}">Ne plus recevoir ces emails</a></p>"""


def _musician_html(name: str, second: bool, user_id: str) -> str:
    intro = "Ça fait un moment !" if second else "Ton essai Musicien PRO est terminé."
    return f"""
<p>Salut {name or ''},</p>
<p>{intro} Avec PRO, tu retrouves « Trouver une scène », le filtre GUSO, ton projet solo nommé et ton badge PRO.</p>
<p><a href="{_app_url()}/tarifs" style="background:#d946ef;color:#fff;padding:10px 18px;border-radius:999px;text-decoration:none">Repasser PRO</a></p>
<p>Merci de faire vivre la scène 🎸<br/>L'équipe Jam Connexion</p>
<p style="font-size:11px;color:#888">Tu ne recevras pas plus de {MAX_SENDS} rappels. <a href="{_optout_url(user_id)}">Ne plus recevoir ces emails</a></p>"""


async def _mark(db, u: dict) -> bool:
    """Réserve l'envoi (évite les doublons si 2 exécutions se chevauchent)."""
    count = u.get("winback_sent_count") or 0
    res = await db.users.update_one(
        {"id": u["id"], "winback_sent_count": u.get("winback_sent_count")},
        {"$set": {"winback_sent_count": count + 1, "winback_last_sent": datetime.now(timezone.utc).isoformat()}},
    )
    return bool(res.modified_count)


async def _log(db, u: dict, role: str) -> None:
    await db.winback_log.insert_one({"user_id": u["id"], "role": role, "n": (u.get("winback_sent_count") or 0) + 1,
                                     "sent_at": datetime.now(timezone.utc).isoformat()})


async def send_winbacks(db) -> dict:
    from utils.email import send_email
    from utils.trial_guard import has_used_trial
    now = datetime.now(timezone.utc)
    sent = {"venues": 0, "musicians": 0}
    fields = {"_id": 0, "id": 1, "email": 1, "name": 1, "trial_end": 1, "signup_trial_end": 1, "subscription_cancelled": 1,
              "trial_expired_at": 1, "winback_sent_count": 1, "winback_last_sent": 1, "winback_opt_out": 1}

    async for u in db.users.find({"role": "venue", "has_active_subscription": {"$ne": True}, "is_test_account": {"$ne": True},
                                  "subscription_status": {"$in": ["expired", "cancelled"]}}, fields):
        end = _dt(u.get("subscription_cancelled")) or _dt(u.get("trial_end")) or _dt(u.get("signup_trial_end")) or _dt(u.get("trial_expired_at"))
        if not u.get("email") or not _due(u, end, now) or not await _mark(db, u):
            continue
        venue = await db.venues.find_one({"user_id": u["id"]}, {"_id": 0, "name": 1}) or {}
        second = (u.get("winback_sent_count") or 0) == 1
        bonus = not await has_used_trial(db, u["id"], u["email"])
        try:
            await send_email(u["email"], "Votre établissement vous attend sur Jam Connexion",
                             _venue_html(venue.get("name") or u.get("name"), second, bonus, u["id"]))
            sent["venues"] += 1
            await _log(db, u, "venue")
        except Exception as e:
            logger.warning(f"[winback] venue {u['id']}: {e}")

    async for m in db.musicians.find({"stripe_subscription_id": {"$nin": [None, ""]}, "subscription_tier": {"$ne": "pro"}},
                                     {"_id": 0, "user_id": 1, "pseudo": 1, "subscription_expires": 1, "subscription_trial_end": 1}):
        u = await db.users.find_one({"id": m["user_id"], "role": "musician", "is_test_account": {"$ne": True}}, fields)
        if not u or not u.get("email"):
            continue
        end = _dt(u.get("subscription_cancelled")) or _dt(m.get("subscription_expires")) or _dt(m.get("subscription_trial_end"))
        if not _due(u, end, now) or not await _mark(db, u):
            continue
        second = (u.get("winback_sent_count") or 0) == 1
        try:
            await send_email(u["email"], "Ton profil PRO t'attend sur Jam Connexion", _musician_html(m.get("pseudo") or u.get("name"), second, u["id"]))
            sent["musicians"] += 1
            await _log(db, u, "musician")
        except Exception as e:
            logger.warning(f"[winback] musician {u['id']}: {e}")
    logger.info(f"[winback] relances envoyées : {sent}")
    return sent


SUMMARY_EMAIL = "jamconnexion11@gmail.com"


def _fr(d: datetime) -> str:
    return d.strftime("%d/%m/%Y")


PROFILES = {"venue": "venues", "musician": "musicians", "melomane": "melomanes"}


async def _top_cities(db, lo: str, hi: str, limit: int = 3) -> list:
    """Villes des profils créés par les nouveaux inscrits de la semaine (sans ville renseignée : ignorés)."""
    from collections import Counter
    counts, names = Counter(), {}
    async for u in db.users.find({"role": {"$in": list(PROFILES)}, "created_at": {"$gte": lo, "$lt": hi}, "is_test_account": {"$ne": True}}, {"_id": 0, "id": 1, "role": 1}):
        p = await db[PROFILES[u["role"]]].find_one({"user_id": u["id"]}, {"_id": 0, "city": 1}) or {}
        city = (p.get("city") or "").strip()
        if city:
            key = city.lower()
            names.setdefault(key, city)
            counts[key] += 1
    return [(names[k], n) for k, n in counts.most_common(limit)]


def _cities_html(cities: list) -> str:
    if not cities:
        return "<p style='color:#888'>Aucune ville renseignée par les nouveaux inscrits cette semaine.</p>"
    items = "".join(f"<li>{c} : <strong>{n}</strong> inscrit{'s' if n > 1 else ''}</li>" for c, n in cities)
    return f"<ol>{items}</ol>"


def _trend(now: int, before: int) -> str:
    """Comparaison avec la semaine précédente : ▲ vert, ▼ rouge, = gris."""
    diff = now - before
    if diff == 0:
        return f"<span style='color:#888'>= stable (semaine précédente : {before})</span>"
    pct = f" ({'+' if diff > 0 else ''}{round(100 * diff / before)} %)" if before else ""
    color, arrow = ("#16a34a", "▲") if diff > 0 else ("#dc2626", "▼")
    return f"<span style='color:{color}'>{arrow} {'+' if diff > 0 else ''}{diff}{pct} vs semaine précédente ({before})</span>"


async def send_weekly_summary(db, today: datetime | None = None) -> bool:
    """Build 320zo — chaque lundi : bilan des 7 derniers jours (inscriptions, relances, réabonnements)."""
    from routes.admin_double_trials import winback_stats
    from utils.email import send_email
    today = today or datetime.now(timezone.utc)
    end = today.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=today.weekday())
    start = end - timedelta(days=7)
    key = f"winback_weekly:{start:%Y-%m-%d}"
    if await db.app_settings.find_one_and_update({"key": key}, {"$setOnInsert": {"key": key, "at": today.isoformat()}}, upsert=True):
        return False
    lo, hi = start.isoformat(), end.isoformat()
    prev_lo = (start - timedelta(days=7)).isoformat()
    nt = {"is_test_account": {"$ne": True}}  # Build 322
    signups = {r: await db.users.count_documents({"role": r, "created_at": {"$gte": lo, "$lt": hi}, **nt}) for r in ("venue", "musician", "melomane")}
    before = {r: await db.users.count_documents({"role": r, "created_at": {"$gte": prev_lo, "$lt": lo}, **nt}) for r in ("venue", "musician", "melomane")}
    top_cities = await _top_cities(db, lo, hi)
    # Build 324x — visiteurs du site (compteur anonyme)
    async def _visits(d0):
        days = [(d0 + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
        rows = await db.site_visits.aggregate([{"$match": {"d": {"$in": days}}},
                                               {"$group": {"_id": None, "n": {"$sum": 1}, "v": {"$addToSet": "$v"}}}]).to_list(1)
        return (len(rows[0]["v"]), rows[0]["n"]) if rows else (0, 0)
    vis, vis_n = await _visits(start)
    vis_before, _ = await _visits(start - timedelta(days=7))
    week = {r: {"sent": 0, "back": 0} for r in ("venue", "musician")}
    async for l in db.winback_log.find({"sent_at": {"$gte": lo, "$lt": hi}}, {"_id": 0, "role": 1}):
        week[l["role"]]["sent"] += 1
    data = await winback_stats(None)
    for r in data["rows"]:
        if r["resubscribed_at"] and lo <= r["resubscribed_at"] < hi:
            week[r["role"]]["back"] += 1
    total = data["stats"]
    label = f"du {_fr(start)} au {_fr(end - timedelta(days=1))}"
    td = "style='padding:6px 12px'"

    def line(role, name):
        return (f"<tr><td {td}>{name}</td><td {td}>{week[role]['sent']}</td><td {td}>{week[role]['back']}</td>"
                f"<td {td}>{total[role]['sent']} relances · {total[role]['resubscribed']} réabonnés ({total[role]['rate']} %)</td></tr>")

    html = f"""
<h2>Bilan Jam Connexion — semaine {label}</h2>
<h3>Nouveaux inscrits</h3>
<ul>
<li>Établissements : <strong>{signups['venue']}</strong> {_trend(signups['venue'], before['venue'])}</li>
<li>Musiciens & artistes : <strong>{signups['musician']}</strong> {_trend(signups['musician'], before['musician'])}</li>
<li>Mélomanes : <strong>{signups['melomane']}</strong> {_trend(signups['melomane'], before['melomane'])}</li>
</ul>
<h3>Visiteurs du site</h3>
<ul>
<li>Visiteurs : <strong>{vis}</strong> {_trend(vis, vis_before)}</li>
<li>Visites : <strong>{vis_n}</strong></li>
</ul>
<h3>Villes les plus actives</h3>
{_cities_html(top_cities)}
<h3>Relances</h3>
<table style="border-collapse:collapse;border:1px solid #ddd">
<tr style="background:#f4f4f4"><th {td}></th><th {td}>Relances parties</th><th {td}>Réabonnements</th><th {td}>Depuis le début</th></tr>
{line("venue", "Établissements")}
{line("musician", "Musiciens PRO")}
</table>
<p>Le détail compte par compte est dans votre admin, onglet « Relances ».</p>"""
    try:
        await send_email(SUMMARY_EMAIL, f"Bilan de la semaine {label}", html)
    except Exception as e:
        logger.warning(f"[winback] bilan hebdo non envoyé : {e}")
    return True
