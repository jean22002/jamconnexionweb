"""Build 272 — Push natif pour chaque notification de la cloche (préférences respectées, jamais bloquant)."""
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# type de notification → clé de préférence (par collection de profil)
_PREF_BY_TYPE = {
    "new_message": "new_messages", "message": "new_messages", "direct": "new_messages",
    "friend_request": "friend_requests", "friend_accepted": "friend_requests",
    "badge_unlocked": "badges_unlocked", "badge": "badges_unlocked",
    "application_response": "application_response", "application_accepted": "application_response",
    "accepted_application": "application_response", "application_rejected": "application_response",
    "cancellation_approved": "application_response", "cancellation_refused": "application_response",
    "stage_alert_match": "new_event_match", "nearby_jam_alert": "new_event_match",
    "jam": "new_event_match", "concert": "new_event_match", "karaoke": "new_event_match", "spectacle": "new_event_match",
    "pro_trial_ending": "subscription_expiring",
    "plateau_group": "plateaus",
    "band_event": "upcoming_events", "event": "upcoming_events", "confirmed_concert": "upcoming_events",
    # établissement
    "new_participation": "new_participants", "new_application": "new_applications",
    "cancellation_requested": "application_cancellation",
    "venue_subscription": "new_followers", "subscribed": "new_followers", "subscribe": "new_followers",
}
_VENUE_PREF = {"new_messages": "new_messages", "new_participants": "new_participants",
               "new_applications": "new_applications", "application_cancellation": "application_cancellation",
               "new_followers": "new_followers"}
_PROFILE_COLL = {"musician": "musicians", "venue": "venues", "melomane": "melomanes"}


async def _push_allowed(db, user_id: str, notif_type: str) -> bool:
    key = _PREF_BY_TYPE.get(notif_type) or ("plateaus" if notif_type.startswith("plateau") else None)
    if not key:
        return True
    user = await db.users.find_one({"id": user_id}, {"_id": 0, "role": 1})
    coll = _PROFILE_COLL.get((user or {}).get("role"))
    if not coll:
        return True
    profile = await db[coll].find_one({"user_id": user_id}, {"_id": 0, "notification_preferences": 1})
    prefs = (profile or {}).get("notification_preferences") or {}
    if coll == "venues":
        key = _VENUE_PREF.get(key, key)
    return prefs.get(key, True) is not False


async def push_for_notification(db, user_id: str, notif_type: str, title: str, message: str,
                                link: Optional[str] = None, notif_id: Optional[str] = None,
                                data: Optional[dict] = None) -> None:
    """Envoie la bannière push correspondant à une notification interne. Ne lève jamais d'exception."""
    try:
        if not user_id or not title or not message:
            return
        if not await _push_allowed(db, user_id, notif_type or ""):
            return
        from routes.push import send_push
        payload = {"title": title, "message": message, "type": notif_type, **(data or {})}
        if link:
            payload["action_url"] = link
        await send_push(recipients=[user_id], data=payload,
                        idempotency_key=f"notif-{notif_id}" if notif_id else None)
    except Exception as e:
        logger.warning(f"[push] notification push failed ({notif_type}) for {user_id}: {e}")


def push_doc(db, doc: dict) -> None:
    """Déclenche le push d'un document de notification déjà inséré (en arrière-plan)."""
    import asyncio
    asyncio.create_task(push_for_notification(
        db, doc.get("user_id"), doc.get("type"), doc.get("title"), doc.get("message"),
        doc.get("link"), doc.get("id")))
