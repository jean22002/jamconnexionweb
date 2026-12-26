from pydantic import BaseModel, ConfigDict, field_validator, model_validator
from typing import List, Optional, Dict, Any
import re

def _blank_to_none(data, keys):
    if isinstance(data, dict):
        for k in keys:
            if isinstance(data.get(k), str) and not data[k].strip():
                data[k] = None
    return data


class BandInfo(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def _lenient(cls, data):
        data = _blank_to_none(data, ("members_count",))
        if isinstance(data, dict):
            for k in ("music_styles", "looking_for_profiles", "payment_methods"):
                if data.get(k) is None:
                    data.pop(k, None)
            if isinstance(data.get("members_count"), str):
                digits = "".join(c for c in data["members_count"] if c.isdigit())
                data["members_count"] = int(digits) if digits else None
            if data.get("members_count") is not None and not isinstance(data["members_count"], (int, float)):
                data["members_count"] = None
        return data

    # Build 320 — identifiants conservés : sans eux, chaque sauvegarde du profil recréait le groupe
    id: Optional[str] = None
    band_id: Optional[str] = None
    invite_code: Optional[str] = None
    name: str
    photo: Optional[str] = None
    description: Optional[str] = None
    members_count: Optional[int] = None
    music_styles: List[str] = []
    facebook: Optional[str] = None
    instagram: Optional[str] = None
    youtube: Optional[str] = None
    website: Optional[str] = None
    bandcamp: Optional[str] = None
    looking_for_concerts: bool = True
    looking_for_members: bool = False
    looking_for_profiles: List[str] = []  # Profils recherchés (batteur, guitariste, etc.)
    is_public: bool = True
    # Nouveaux champs
    band_type: Optional[str] = None
    jam_host: bool = False  # Build 320zd — projet Solo « animateur de bœuf »
    karaoke_host: bool = False
    spectacle_host: bool = False
    repertoire_type: Optional[str] = None
    show_duration: Optional[str] = None
    admin_id: Optional[str] = None
    has_sound_engineer: bool = False
    is_association: bool = False
    association_name: Optional[str] = None
    has_label: bool = False
    label_name: Optional[str] = None
    label_city: Optional[str] = None
    # Location info
    city: Optional[str] = None
    postal_code: Optional[str] = None
    department: Optional[str] = None
    department_name: Optional[str] = None
    region: Optional[str] = None
    # Comptabilité / Paiements
    payment_methods: List[str] = []  # ["facture", "guso"]

class MusicianConcert(BaseModel):
    # Build 320c — champs des concerts automatiques (horaires, type, titre, source…) conservés à la sauvegarde
    model_config = ConfigDict(extra="allow")
    id: Optional[str] = None
    date: Optional[str] = None
    venue_id: Optional[str] = None
    venue_name: Optional[str] = None
    city: Optional[str] = None
    description: Optional[str] = None
    # PRO: Comptabilité fields
    cachet: Optional[float] = None  # Amount in euros
    payment_status: Optional[str] = "pending"  # "pending", "paid", "canceled"
    payment_date: Optional[str] = None  # ISO date
    invoice_url: Optional[str] = None  # Storage path to uploaded invoice
    invoice_filename: Optional[str] = None  # Original filename
    invoice_uploaded_at: Optional[str] = None  # ISO datetime
    invoice_number: Optional[str] = None  # Invoice reference number
    formation_type: Optional[str] = None  # "solo", "duo", "groupe"
    band_name: Optional[str] = None  # If groupe
    region: Optional[str] = None
    department: Optional[str] = None
    notes: Optional[str] = None  # Private notes
    # GUSO specific fields
    is_guso: bool = False  # Si ce concert compte pour le GUSO
    guso_hours: Optional[float] = None  # DEPRECATED: Nombre d'heures GUSO (ne plus utiliser)
    guso_contract_type: Optional[str] = None  # "cdd_usage", "cachet", "other"
    guso_declared: bool = False  # Si déjà déclaré au GUSO
    # OFFICIAL INTERMITTENCE LOGIC (France Travail)
    cachet_type: Optional[str] = None  # "isolé" (12h) ou "groupé" (8h) - LOGIQUE OFFICIELLE

    @model_validator(mode="before")
    @classmethod
    def _lenient(cls, data):
        data = _blank_to_none(data, ("cachet", "guso_hours"))
        if isinstance(data, dict):
            for k in ("cachet", "guso_hours"):
                if isinstance(data.get(k), str):
                    try:
                        data[k] = float(data[k].replace(",", ".").replace("€", "").strip())
                    except ValueError:
                        data[k] = None
            for k in ("is_guso", "guso_declared"):
                if data.get(k) is None:
                    data.pop(k, None)
        return data

class MusicianProfile(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def _lenient(cls, data):
        data = _blank_to_none(data, ("age", "experience_years", "latitude", "longitude", "temporary_latitude", "temporary_longitude"))
        if isinstance(data, dict):
            for k in ("instruments", "music_styles", "bands", "concerts"):
                if data.get(k) is None:
                    data.pop(k, None)
            for k in ("has_band", "is_guso_member", "temporary_location_enabled", "subscription_tier", "subscription_status"):
                if data.get(k) is None:
                    data.pop(k, None)
        return data

    pseudo: str
    artist_type: Optional[str] = None
    spectacle_genres: Optional[List[str]] = None  # Build 307
    age: Optional[int] = None
    profile_image: Optional[str] = None
    bio: Optional[str] = None
    instruments: List[str] = []
    music_styles: List[str] = []
    experience_years: Optional[int] = None
    experience_level: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    department: Optional[str] = None
    region: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    facebook: Optional[str] = None
    instagram: Optional[str] = None
    youtube: Optional[str] = None
    bandcamp: Optional[str] = None
    has_band: bool = False
    band: Optional[BandInfo] = None
    bands: List[BandInfo] = []
    solo_profile: Optional[Dict[str, Any]] = None
    concerts: List[MusicianConcert] = []
    # GUSO Information
    guso_number: Optional[str] = None  # Numéro d'identifiant GUSO
    is_guso_member: bool = False  # Si le musicien est au GUSO
    # Temporary location (hybrid geolocation system)
    temporary_location_enabled: bool = False
    temporary_latitude: Optional[float] = None
    temporary_longitude: Optional[float] = None
    temporary_city: Optional[str] = None
    temporary_location_expires: Optional[str] = None  # ISO datetime
    # PRO Subscription
    subscription_tier: str = "free"  # "free", "pro"
    subscription_status: str = "inactive"  # "active", "inactive", "canceled", "past_due"
    subscription_started: Optional[str] = None  # ISO datetime
    subscription_expires: Optional[str] = None  # ISO datetime
    stripe_customer_id: Optional[str] = None
    stripe_subscription_id: Optional[str] = None

    @field_validator("guso_number", mode="before")
    @classmethod
    def _validate_guso_number(cls, v):
        """Autorise None/vide OU exactement 12 chiffres (espaces/tirets/points tolérés)."""
        if v is None or v == "":
            return None
        cleaned = str(v).strip().replace(" ", "").replace("-", "").replace(".", "")
        if not re.match(r"^\d{12}$", cleaned):
            raise ValueError("Le numéro GUSO doit contenir exactement 12 chiffres")
        return cleaned

class MusicianProfileResponse(BaseModel):
    id: str
    phone_public: bool = False  # Build 302 — téléphone visible des autres seulement si true
    # Build 302 — âge : affichés seulement à l'utilisateur lui-même
    is_adult: Optional[bool] = None
    birth_date_missing: Optional[bool] = None
    user_id: str
    pseudo: str
    artist_type: Optional[str] = "Musicien"
    spectacle_genres: List[str] = []  # Build 307
    age: Optional[int] = None
    profile_image: Optional[str] = None
    bio: Optional[str] = None
    instruments: List[str] = []
    music_styles: List[str] = []
    experience_years: Optional[int] = None
    experience_level: Optional[str] = None
    city: Optional[str] = None
    postal_code: Optional[str] = None
    department: Optional[str] = None
    region: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    facebook: Optional[str] = None
    instagram: Optional[str] = None
    youtube: Optional[str] = None
    bandcamp: Optional[str] = None
    has_band: bool = False
    band: Optional[Dict[str, Any]] = None
    bands: List[Dict[str, Any]] = []
    solo_profile: Optional[Dict[str, Any]] = None
    concerts: List[Dict[str, Any]] = []
    # Build 152.15 — expose upcoming concerts (populés lors de l'acceptation d'une candidature)
    upcoming_concerts: List[Dict[str, Any]] = []
    friends_count: int = 0
    created_at: str
    # Temporary location (hybrid geolocation system)
    temporary_location_enabled: bool = False
    temporary_latitude: Optional[float] = None
    temporary_longitude: Optional[float] = None
    temporary_city: Optional[str] = None
    temporary_location_expires: Optional[str] = None  # ISO datetime
    # Computed field for display
    display_location: Optional[str] = None  # "En déplacement à Paris" or just city
    # PRO Subscription
    subscription_tier: str = "free"  # "free", "pro"
    subscription_status: str = "inactive"  # "active", "inactive", "canceled", "past_due"
    subscription_started: Optional[str] = None  # ISO datetime
    subscription_expires: Optional[str] = None  # ISO datetime
    # Build 271 — exposés pour l'app (affichage PRO)
    is_pro: bool = False
    billing_cycle: Optional[str] = None
    subscription_trial_end: Optional[str] = None
    # GUSO — le numéro n'est renvoyé qu'au musicien lui-même (coffre chiffré) ; public : badge neutre seulement
    guso_number: Optional[str] = None
    is_guso_member: bool = False
    guso_number_set: bool = False
    guso_ready: bool = False
    # Build 215 (sync mobile) — Champs additionnels acceptés en PATCH partial.
    banner_image: Optional[str] = None

    @model_validator(mode="after")
    def _compute_is_pro(self):
        # Build 271 — is_pro toujours cohérent avec l'abonnement Stripe synchronisé
        self.is_pro = self.subscription_tier == "pro" and self.subscription_status in ("trialing", "active")
        self.guso_ready = bool(self.guso_number_set) and self.is_pro
        self.is_guso_member = self.guso_ready
        return self


class FriendRequest(BaseModel):
    to_user_id: str


class FriendRequestResponse(BaseModel):
    id: str
    from_user_id: str
    from_user_name: str
    from_user_image: Optional[str] = None
    to_user_id: str
    status: str  # pending, accepted, rejected
    created_at: str

class BandJoinRequest(BaseModel):
    band_name: str
    message: Optional[str] = None
    musician_name: str

class BandJoinRequestResponse(BaseModel):
    id: str
    band_name: str
    musician_id: str
    musician_name: str
    admin_id: str
    message: Optional[str] = None
    status: str  # pending, accepted, rejected
    created_at: str


class ConcertUpdateRequest(BaseModel):
    """Model for updating concert payment information"""
    payment_status: Optional[str] = None
    payment_date: Optional[str] = None
    cachet: Optional[float] = None
    invoice_url: Optional[str] = None
    invoice_number: Optional[str] = None
    notes: Optional[str] = None
    # GUSO fields
    cachet_type: Optional[str] = None  # "isolé" or "groupé"
    guso_hours: Optional[float] = None  # Custom hours
    guso_contract_type: Optional[str] = None
