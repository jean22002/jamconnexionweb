import os


def get_stripe_key() -> str:
    """Build 241 — clé Stripe unique pour tout le serveur (STRIPE_SECRET_KEY prioritaire)."""
    return os.environ.get("STRIPE_SECRET_KEY") or os.environ.get("STRIPE_API_KEY")


MUSICIAN_TRIAL_DAYS = {"monthly": 60, "yearly": 90}
VENUE_TRIAL_DAYS = {"monthly": (180, 90), "yearly": (210, 120)}  # (200 premiers, au-delà)
MUSICIAN_YEARLY_CENTS = 4990
VENUE_YEARLY_CENTS = 9999

# Build 258 — tarifs officiels Stripe (montants inchangés) et portails client distincts par rôle
PRICE_IDS = {
    "musician": {"monthly": "price_1Ts4y5BykagrgoTUpDjrgOhS", "yearly": "price_1Ts5uQBykagrgoTUxFK8c6SQ"},
    "venue": {"monthly": "price_1Ts50gBykagrgoTUYVtaNj8T", "yearly": "price_1Ts60uBykagrgoTUM5C3iem5"},
}
PORTAL_CONFIGS = {"musician": "bpc_1Ul9beBykagrgoTUe05M8Qiu", "venue": "bpc_1Ul9bfBykagrgoTUHgd3xnhO"}
VENUE_EARLY_LIMIT = 200
