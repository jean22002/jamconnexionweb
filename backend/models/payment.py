from typing import Optional
from pydantic import BaseModel

class CheckoutRequest(BaseModel):
    origin_url: str
    billing_cycle: Optional[str] = "monthly"  # Build 241 — "monthly" | "yearly"
    # Build 302 — paiement Stripe depuis l'app (Apple / Google)
    store_platform: Optional[str] = "web"
    external_purchase_token: Optional[str] = None
    external_token_type: Optional[str] = None
    os_version: Optional[str] = None
