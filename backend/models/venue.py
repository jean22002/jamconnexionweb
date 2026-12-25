from pydantic import BaseModel
from typing import List, Optional

class VenueProfile(BaseModel):
    name: str
    description: Optional[str] = None
    profile_image: Optional[str] = None
    cover_image: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    department: Optional[str] = None
    region: Optional[str] = None
    postal_code: Optional[str] = None
    latitude: Optional[float] = 0.0
    longitude: Optional[float] = 0.0
    phone: Optional[str] = None
    website: Optional[str] = None
    facebook: Optional[str] = None
    instagram: Optional[str] = None
    has_stage: bool = False
    has_sound_engineer: bool = False
    has_pa_system: bool = False
    has_lights: bool = False
    stage_size: Optional[str] = None
    pa_mixer_name: Optional[str] = None
    pa_speakers_name: Optional[str] = None
    pa_power: Optional[str] = None
    has_auto_light: bool = False
    has_light_table: bool = False
    equipment: List[str] = []
    music_styles: List[str] = []
    opening_hours: Optional[str] = None
    show_reviews: bool = True
    allow_messages_from: str = "everyone"
    gallery: List[str] = []
    is_guso: bool = False  # Établissement affilié au GUSO
    venue_type: Optional[str] = None  # Build 327 — catégorie (bar, festival, association…)
    show_admin_address: bool = False  # Build 327 — organisateur : adresse administrative publique ?

class VenueProfileResponse(BaseModel):
    id: str
    # Build 302 — âge : affichés seulement à l'utilisateur lui-même
    is_adult: Optional[bool] = None
    birth_date_missing: Optional[bool] = None
    user_id: str
    name: str
    description: Optional[str] = None
    profile_image: Optional[str] = None
    cover_image: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    department: Optional[str] = None
    region: Optional[str] = None
    postal_code: Optional[str] = None
    latitude: Optional[float] = 0.0
    longitude: Optional[float] = 0.0
    phone: Optional[str] = None
    website: Optional[str] = None
    facebook: Optional[str] = None
    instagram: Optional[str] = None
    has_stage: bool = False
    has_sound_engineer: bool = False
    has_pa_system: bool = False
    has_lights: bool = False
    stage_size: Optional[str] = None
    pa_mixer_name: Optional[str] = None
    pa_speakers_name: Optional[str] = None
    pa_power: Optional[str] = None
    has_auto_light: bool = False
    has_light_table: bool = False
    equipment: List[str] = []
    music_styles: List[str] = []
    opening_hours: Optional[str] = None
    created_at: Optional[str] = None
    subscription_status: Optional[str] = None
    trial_end: Optional[str] = None
    trial_days_left: Optional[int] = None
    subscribers_count: int = 0
    show_reviews: bool = True
    allow_messages_from: str = "everyone"
    gallery: List[str] = []
    gallery_tags: List[dict] = []  # Build 327j — [{url, tag}]
    is_guso: bool = False  # Établissement affilié au GUSO
    venue_type: Optional[str] = None  # Build 327 — catégorie (bar, festival, association…)
    show_admin_address: bool = False  # Build 327 — organisateur : adresse administrative publique ?
    # Build 215 (sync mobile) — Champs additionnels acceptés en PATCH partial.
    capacity: Optional[int] = None
    amenities: List[str] = []
    banner_image: Optional[str] = None

class VenueSubscription(BaseModel):
    venue_id: str

class NearbySearchRequest(BaseModel):
    latitude: float
    longitude: float
    radius_km: float = 100.0
