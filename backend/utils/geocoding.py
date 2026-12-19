import httpx
from math import radians, sin, cos, sqrt, atan2
from typing import Optional, Tuple
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)

async def geocode_city(city_name: str) -> Tuple[Optional[float], Optional[float]]:
    """
    Get GPS coordinates from city name using French government API.
    
    Priorité :
      1. Match exact (insensible à la casse + accents) sur le nom de commune
      2. À match équivalent, prendre la plus grosse population
      3. Sinon, prendre le 1er résultat de l'API (par défaut)
    
    Évite le piège classique où "Paris" remonte "Parisot" (commune de 1k hab).
    """
    if not city_name:
        return None, None

    def _norm(s: str) -> str:
        import unicodedata
        s = unicodedata.normalize("NFD", s or "")
        s = "".join(c for c in s if unicodedata.category(c) != "Mn")
        return s.lower().strip().replace("-", " ").replace("'", " ")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"https://geo.api.gouv.fr/communes?nom={city_name}&fields=centre,population&limit=15&boost=population",
                timeout=5.0
            )
            data = response.json()
            if not data:
                return None, None
            
            target = _norm(city_name)
            
            # Préférer un match exact, sinon retomber sur le plus peuplé
            def sort_key(c):
                name_match = 0 if _norm(c.get("nom", "")) == target else 1
                # population décroissante (donc on inverse en négatif)
                pop = -(c.get("population") or 0)
                return (name_match, pop)
            
            data.sort(key=sort_key)
            
            coords = data[0].get("centre", {}).get("coordinates")
            if coords and len(coords) == 2:
                return coords[1], coords[0]  # lat, lon
    except Exception:
        pass
    return None, None


async def normalize_location(update: dict) -> None:
    """Build 320b — ville reçue : code postal, département et région alignés sur la commune officielle (geo.api.gouv.fr)."""
    city = (update.get("city") or "").strip()
    if not city:
        return
    import unicodedata

    def _n(s):
        s = unicodedata.normalize("NFD", str(s or ""))
        return "".join(c for c in s if unicodedata.category(c) != "Mn").lower().strip().replace("-", " ").replace("'", " ")

    try:
        async with httpx.AsyncClient() as client:
            r = await client.get(
                "https://geo.api.gouv.fr/communes",
                params={"nom": city, "fields": "codesPostaux,codeDepartement,departement,region,centre,population", "boost": "population", "limit": 20},
                timeout=5.0,
            )
            communes = [c for c in (r.json() or []) if _n(c.get("nom")) == _n(city)]
    except Exception as e:
        logger.warning(f"normalize_location: API indisponible pour '{city}': {e}")
        return
    if not communes:
        return
    postal = str(update.get("postal_code") or "").strip()
    match = next((c for c in communes if postal and postal in (c.get("codesPostaux") or [])), None)
    dept = str(update.get("department") or "").strip()
    if match is None and postal == "" and dept:
        match = next((c for c in communes if _n(dept) in (_n(c.get("codeDepartement")), _n((c.get("departement") or {}).get("nom")))), None)
    consistent = match is not None and (not dept or _n(dept) in (_n(match.get("codeDepartement")), _n((match.get("departement") or {}).get("nom"))))
    if consistent:
        update["department_name"] = (match.get("departement") or {}).get("nom")
        update["region"] = (match.get("region") or {}).get("nom")
        return
    if match is None and len(communes) > 1 and (postal or dept):
        return  # homonymes et indices contradictoires : on ne devine pas
    c = match or max(communes, key=lambda x: x.get("population") or 0)
    codes = c.get("codesPostaux") or []
    # Plusieurs codes postaux (ex. Lyon 69001→69009) : on n'en choisit pas un arbitrairement
    update["postal_code"] = postal if postal in codes else (codes[0] if len(codes) == 1 else "")
    update["department"] = c.get("codeDepartement")
    update["department_name"] = (c.get("departement") or {}).get("nom")
    update["region"] = (c.get("region") or {}).get("nom")
    coords = (c.get("centre") or {}).get("coordinates")
    if coords and len(coords) == 2:
        update["latitude"], update["longitude"] = coords[1], coords[0]
    logger.info(f"normalize_location: '{city}' corrigé → {update['postal_code']} ({update['department']}, {update['region']})")

async def geocode_address(data: dict):
    """Geocode a city and postal code to get coordinates"""
    city = data.get("city")
    postal_code = data.get("postal_code")
    
    if not city:
        raise HTTPException(status_code=400, detail="City is required")
    
    try:
        latitude, longitude = await geocode_city(city)
        
        if not latitude or not longitude:
            raise HTTPException(status_code=404, detail="Unable to geocode the provided address")
        
        return {
            "latitude": latitude,
            "longitude": longitude,
            "city": city,
            "postal_code": postal_code
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Geocoding error: {str(e)}")
        raise HTTPException(status_code=500, detail="Error during geocoding")


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two GPS coordinates in kilometers"""
    R = 6371  # Earth radius in km
    
    lat1_rad = radians(lat1)
    lat2_rad = radians(lat2)
    delta_lat = radians(lat2 - lat1)
    delta_lon = radians(lon2 - lon1)
    
    a = sin(delta_lat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(delta_lon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    
    return R * c


async def reverse_geocode_city(latitude: float, longitude: float) -> Optional[str]:
    """Nom de la commune française aux coordonnées données (None si hors France ou API indisponible)."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://geo.api.gouv.fr/communes",
                params={"lat": latitude, "lon": longitude, "fields": "nom,codesPostaux", "limit": 1},
                timeout=5.0,
            )
            data = response.json() if response.status_code == 200 else []
            return data[0].get("nom") if data else None
    except Exception as e:
        logger.warning(f"Reverse geocoding failed ({latitude}, {longitude}): {e}")
        return None
