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

# Build 311 — TVA France 20 % incluse (taux fixe, sans Stripe Tax) : prix TTC inchangés
VAT_KEY = "jc_fr_vat_20_inclusive"
_vat_rate_id = None


def get_vat_rate_id() -> str:
    global _vat_rate_id
    if _vat_rate_id:
        return _vat_rate_id
    import stripe
    key = get_stripe_key()
    for t in stripe.TaxRate.list(active=True, limit=100, api_key=key).auto_paging_iter():
        if t.metadata.get("jc_key") == VAT_KEY:
            _vat_rate_id = t.id
            return t.id
    t = stripe.TaxRate.create(display_name="TVA", description="TVA France 20 % incluse", percentage=20,
                              inclusive=True, country="FR", jurisdiction="FR", tax_type="vat",
                              metadata={"jc_key": VAT_KEY}, api_key=key)
    _vat_rate_id = t.id
    return t.id


def ensure_subscription_vat(subscription) -> bool:
    """Applique la TVA fixe aux prochaines factures, sans proratisation ni changement de montant."""
    import stripe
    vat = get_vat_rate_id()
    if subscription.get("status") not in ("active", "trialing", "past_due", "unpaid", "incomplete"):
        return False
    current = [t if isinstance(t, str) else t.get("id") for t in (subscription.get("default_tax_rates") or [])]
    auto = (subscription.get("automatic_tax") or {}).get("enabled")
    if current == [vat] and not auto:
        return False
    stripe.Subscription.modify(subscription["id"], default_tax_rates=[vat], automatic_tax={"enabled": False},
                               proration_behavior="none", api_key=get_stripe_key())
    return True


def backfill_subscriptions_vat() -> int:
    import stripe
    n = 0
    for s in stripe.Subscription.list(status="all", limit=100, api_key=get_stripe_key()).auto_paging_iter():
        if ensure_subscription_vat(s):
            n += 1
    return n


# Build 313c — mode test Stripe (preview) : prix de test identiques, comptes de test uniquement
TEST_PRICES = {"musician": {"monthly": (499, "month"), "yearly": (4990, "year")}, "venue": {"monthly": (999, "month"), "yearly": (9999, "year")}}
TEST_ACCOUNT_DOMAIN = "@jamconnexion-test.fr"
_test_price_ids = {}


def is_allowed_return(url: str, prefixes) -> bool:
    """Build 319 — retour de paiement : schéma de l'app ou domaine exact (pas de jamconnexion.com.autre-site.com)."""
    for p in prefixes:
        if p.endswith("://"):
            if url.startswith(p):
                return True
        elif url == p or url.startswith(p.rstrip("/") + "/") or url.startswith(p.rstrip("/") + "?"):
            return True
    return False


def stripe_mode() -> str:
    return "test" if get_stripe_key().startswith(("sk_test_", "rk_test_")) else "live"


def price_id(role: str, cycle: str) -> str:
    if stripe_mode() == "live":
        return PRICE_IDS[role][cycle]
    lookup = f"jc_{role}_{cycle}"
    if lookup in _test_price_ids:
        return _test_price_ids[lookup]
    import stripe
    key = get_stripe_key()
    found = stripe.Price.list(lookup_keys=[lookup], active=True, limit=1, api_key=key).data
    if not found:
        amount, interval = TEST_PRICES[role][cycle]
        product = stripe.Product.create(name=f"[TEST] {'Musicien PRO' if role == 'musician' else 'Établissement PRO'}", api_key=key)
        found = [stripe.Price.create(product=product.id, unit_amount=amount, currency="eur", recurring={"interval": interval},
                                     lookup_key=lookup, api_key=key)]
    _test_price_ids[lookup] = found[0].id
    return found[0].id


def portal_config(role: str) -> str | None:
    return PORTAL_CONFIGS[role] if stripe_mode() == "live" else None


def period_end(subscription) -> int | None:
    """Fin de période : sur l'objet abonnement (anciennes API) ou sur son 1er élément (API 2025+)."""
    end = subscription.get("current_period_end")
    if end:
        return end
    items = (subscription.get("items") or {}).get("data") or []
    return items[0].get("current_period_end") if items else None
