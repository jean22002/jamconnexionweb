import os as _os
# Build 257 — connexion MongoDB : MONGO_URL_OVERRIDE (secret utilisateur) prioritaire sur MONGO_URL (géré plateforme)
if not _os.environ.get("MONGO_URL_OVERRIDE"):
    from dotenv import dotenv_values as _dv
    _ov = _dv(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".env")).get("MONGO_URL_OVERRIDE")
    if _ov:
        _os.environ["MONGO_URL_OVERRIDE"] = _ov
if _os.environ.get("MONGO_URL_OVERRIDE"):
    _os.environ["MONGO_URL"] = "".join(_os.environ["MONGO_URL_OVERRIDE"].split()).rstrip(".")
# Build 318/319 — preview = base de test + identifiants limités, sinon refus de démarrer (jamais de repli vers la production)
_test_db = (_os.environ.get("DB_NAME_OVERRIDE") or "").strip()
_is_preview = (".preview.emergentagent.com" in (_os.environ.get("APP_URL") or "")
               or bool(_os.environ.get("preview_endpoint"))
               or __import__("socket").gethostname().startswith("agent-env-"))
if _is_preview:
    from urllib.parse import urlparse as _up
    _murl = "".join((_os.environ.get("MONGO_URL_TEST") or "").split()).rstrip(".")
    _admin_user = _up("".join((_os.environ.get("MONGO_URL_OVERRIDE") or "").split())).username
    if not _murl.startswith("mongodb") or not _up(_murl).username or _up(_murl).username == _admin_user:
        raise SystemExit("⛔ PREVIEW : MONGO_URL_TEST absent ou invalide — démarrage refusé (aucun repli vers la production)")
    _test_db = _test_db if _test_db and _test_db != "test_database" else "jamconnexion_test"
    for _k in ("MONGO_URL_OVERRIDE", "MONGO_URL_PRODUCTION"):
        _os.environ.pop(_k, None)
    _os.environ["MONGO_URL"] = _murl
    _os.environ["DB_NAME"] = _test_db
    _os.environ["JC_TEST_DATABASE"] = "1"
    from dotenv import dotenv_values as _dv
    _preview_url = _os.environ.get("PREVIEW_APP_URL") or _dv(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), ".env")).get("PREVIEW_APP_URL")
    if _preview_url:
        _os.environ["APP_URL"] = _preview_url
elif _test_db and _test_db != _os.environ.get("DB_NAME"):
    print(f"⚠️ DB_NAME_OVERRIDE ignoré : APP_URL n'est pas une adresse de preview (base utilisée : {_os.environ.get('DB_NAME')})")

from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.gzip import GZipMiddleware  # NEW: Gzip compression
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone
import os
import logging
from pathlib import Path
import stripe

# Import performance optimization middlewares
from middleware.cache_headers import CacheHeadersMiddleware
from middleware.rate_limit import limiter, rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

# Import utility functions
from utils import geocode_city
from utils.geocoding import geocode_address

# CRITICAL: Middleware to trust Cloudflare proxy headers for WebSocket connections
class CloudflareProxyMiddleware(BaseHTTPMiddleware):
    """Trust Cloudflare's proxy headers for WebSocket and HTTP connections"""
    async def dispatch(self, request, call_next):
        # Trust Cloudflare's real IP header
        if "cf-connecting-ip" in request.headers:
            request.scope["client"] = (request.headers["cf-connecting-ip"], 0)
        
        # Trust Cloudflare's forwarded protocol (http/https)
        if "x-forwarded-proto" in request.headers:
            request.scope["scheme"] = request.headers["x-forwarded-proto"]
        
        # Trust Cloudflare's forwarded host
        if "x-forwarded-host" in request.headers:
            request.scope["server"] = (request.headers["x-forwarded-host"], 443 if request.scope["scheme"] == "https" else 80)
        
        return await call_next(request)

ROOT_DIR = Path(__file__).parent
UPLOADS_DIR = ROOT_DIR / "uploads"
UPLOADS_DIR.mkdir(exist_ok=True)

load_dotenv(ROOT_DIR / '.env')
if os.environ.get("MONGO_URL_OVERRIDE") and not (os.environ.get("JC_TEST_DATABASE") and (os.environ.get("MONGO_URL_TEST") or "").startswith("mongodb")):
    os.environ["MONGO_URL"] = "".join(os.environ["MONGO_URL_OVERRIDE"].split()).rstrip(".")

# Setup logging FIRST
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)
logger.info("🧪 PREVIEW : base de TEST " + os.environ["DB_NAME"] if os.environ.get("JC_TEST_DATABASE") else "🗄️ Base : " + os.environ.get("DB_NAME", ""))
logger.info("🔐 Utilisateur MongoDB : " + (__import__("urllib.parse").parse.urlparse(os.environ.get("MONGO_URL", "")).username or "aucun"))

# MongoDB connection - Use production URL if ENVIRONMENT is production
environment = os.environ.get('ENVIRONMENT', 'development')
if environment == 'production':
    # Emergent uses MONGO_URL directly in production (not MONGO_URL_PRODUCTION)
    mongo_url = os.environ.get('MONGO_URL', os.environ.get('MONGO_URL_PRODUCTION', 'mongodb://localhost:27017'))
    logger.info(f"🌍 Using PRODUCTION MongoDB: {mongo_url.split('@')[1] if '@' in mongo_url else 'Atlas'}")
else:
    mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    logger.info("💻 Using DEVELOPMENT MongoDB: localhost:27017")

# MongoDB Connection with Optimized Pooling and Production Timeouts
client = AsyncIOMotorClient(
    mongo_url,
    maxPoolSize=100,           # Maximum 100 concurrent connections
    minPoolSize=10,            # Keep 10 connections always open
    maxIdleTimeMS=45000,       # Close idle connections after 45s
    serverSelectionTimeoutMS=30000,  # 30s timeout for server selection (increased for K8s)
    connectTimeoutMS=20000,    # 20s connection timeout (increased for production)
    socketTimeoutMS=60000,     # 60s socket timeout
    retryWrites=True,          # Retry failed writes
    retryReads=True,           # Retry failed reads
    heartbeatFrequencyMS=10000,  # Check server health every 10s
    appName="JamConnexion"     # Identify app in MongoDB Atlas logs
)
db = client[os.environ['DB_NAME']]
logger.info("✅ MongoDB Connection Pool configured: maxPoolSize=100, minPoolSize=10, serverSelectionTimeout=30s")

# Stripe configuration
STRIPE_API_KEY = os.environ.get('STRIPE_API_KEY')
STRIPE_PRICE_ID = os.environ.get('STRIPE_PRICE_ID', 'price_1SpH8aBykagrgoTUBAdOU10z')
STRIPE_WEBHOOK_SECRET = os.environ.get('STRIPE_WEBHOOK_SECRET')
SUBSCRIPTION_PRICE = 9.99
from utils.stripe_config import get_stripe_key
stripe.api_key = get_stripe_key()

# Create FastAPI app
app = FastAPI(
    title="Jam Connexion API",
    description="API for connecting musicians with venues",
    version="2.0.0"
)

# CRITICAL: Initialize Socket.IO BEFORE middlewares to avoid conflicts
# This must be done before adding middlewares that could interfere with WebSocket handshake
try:
    from websocket import sio, socket_app, set_db as ws_set_db
    # Mount Socket.IO on /api/socket.io (BEFORE middlewares)
    app.mount('/api/socket.io', socket_app)
    logger.info("✅ WebSocket Socket.IO mounted on /api/socket.io (before middlewares)")
except Exception as e:
    logger.error(f"❌ WebSocket mount failed: {e}")

# Add rate limiter state to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# Build 302 — coordonnées privées : ajouté avant Gzip = au plus près des routes (corps non compressé)
from middleware.privacy import PrivacyMiddleware
app.add_middleware(PrivacyMiddleware)

# PERFORMANCE OPTIMIZATION MIDDLEWARES (Order matters!)
# 1. Gzip Compression - Compress responses (must be first for compression)
app.add_middleware(
    GZipMiddleware,
    minimum_size=1000,  # Only compress responses larger than 1KB
    compresslevel=6     # Balance between speed and compression ratio (1-9)
)

# 2. CORS Configuration (Must be after Gzip for headers to work)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://collapsible-map.preview.emergentagent.com",  # Preview domain
        "https://*.preview.emergentagent.com",  # Mobile development
        "https://preview.emergentagent.com",
        "https://jamconnexion.com",  # Production domain
        "https://www.jamconnexion.com",  # Production domain with www
        "http://localhost:3000",  # Local development
        "http://127.0.0.1:3000"  # Local development
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Cache-Control", "CDN-Cache-Control", "Retry-After"]
)

# 3. Cache Headers Middleware - Adds Cache-Control headers
app.add_middleware(CacheHeadersMiddleware)

# 4. Cloudflare Proxy Middleware - Trust Cloudflare headers for WebSocket
app.add_middleware(CloudflareProxyMiddleware)

# 5. Build 260 — mesure des temps de réponse (en dernier = mesure la plus complète)
from middleware.timing import TimingMiddleware
app.add_middleware(TimingMiddleware)

logger.info("✅ Performance middlewares configured: Gzip, Cache Headers, Rate Limiting, Cloudflare Proxy")

# Create main API router
api_router = APIRouter(prefix="/api")

# Mount static files for uploads under /api prefix
class _PublicUploads(StaticFiles):
    """Build 261 — /api/uploads : images publiques uniquement ; factures et autres documents jamais servis."""
    _ALLOWED = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg")

    async def get_response(self, path, scope):
        parts = path.replace("\\", "/").lower().split("/")
        if "invoices" in parts or not parts[-1].endswith(self._ALLOWED):
            from starlette.responses import PlainTextResponse
            return PlainTextResponse("Not Found", status_code=404)
        return await super().get_response(path, scope)


app.mount("/api/uploads", _PublicUploads(directory=str(UPLOADS_DIR)), name="uploads")

# Import and include refactored routers
from routes import (
    auth_router, account_router, uploads_router, 
    payments_router, webhooks_router,
    messages_router, reviews_router, notifications_router
)
import routes.messages as messages
import routes.reviews as reviews
import routes.notifications as notifications
import routes.melomanes as melomanes
import routes.musicians as musicians
import routes.musician_accounting as musician_accounting
import routes.health_monitor as health_monitor
import routes.venues as venues
import routes.events as events
import routes.planning as planning
import routes.bands as bands
import routes.band_invitations as band_invitations  # NEW: Band member invitations
import routes.badges as badges
import routes.push_notifications as push_notifications
import routes.push as push  # Build 152.9 — Emergent-managed push via SuprSend
import routes.cancellation as cancellation  # Build 152.13 — Cancellation flow extracted from planning
import routes.friends as friends
import routes.reports as reports
import routes.analytics as analytics
import routes.audit as audit  # NEW: Audit logging
import routes.plateaus as plateaus  # Build 217 — Plateaux musicaux
import routes.stage_alerts as stage_alerts  # Build 244 — Alerte nouvelle scène
import routes.gear_ads as gear_ads  # Build 246 — Annonces matos
import routes.musician_ads as musician_ads  # Build 274 — Annonces musiciens dispo
import routes.cron as cron_routes  # Build 251 — crons plateforme
import routes.online_status as online_status
import routes.accounting as accounting
import routes.firebase_push as firebase_push
import routes.chat as chat
import routes.config as config  # NEW: Configuration endpoint for mobile
import routes.moderation as moderation  # NEW: Moderation settings
import routes.moderation_settings as moderation_settings  # NEW: Admin moderation settings
import routes.websocket as websocket  # NEW: WebSocket notifications

# Include routers with basic functionality
api_router.include_router(auth_router)
api_router.include_router(account_router)
api_router.include_router(uploads_router)
api_router.include_router(payments_router)
api_router.include_router(webhooks_router)
# Build 95.13 — Alias pluriel /webhooks/stripe (demande agent mobile)
from routes.webhooks import router_plural as webhooks_router_plural
api_router.include_router(webhooks_router_plural)
api_router.include_router(messages_router)
api_router.include_router(reviews_router)
api_router.include_router(notifications_router)

# Inject DB connection to routers that need it
messages.set_db(db)
reviews.set_db(db)
notifications.set_db(db)
melomanes.set_db(db)
musicians.set_db(db)
events.set_db(db)
planning.set_db(db)
bands.set_db(db)
band_invitations.db = db  # NEW: Band invitations
badges.set_db(db)
push_notifications.set_db(db)
reports.set_db(db)
analytics.set_db(db)
audit.set_db(db)  # NEW: Audit logging
accounting.set_db(db)
musician_accounting.set_db(db)
firebase_push.set_db(db)
chat.set_db(db)
moderation_settings.set_db(db)  # NEW: Admin moderation settings

# Include domain-specific routers
api_router.include_router(melomanes.router)
api_router.include_router(musicians.router)
# Musician accounting MUST be included AFTER musicians.router so that the literal
# routes /musicians/me/accounting/{summary,concerts,export,...} declared inside
# musicians.py win over the catch-all /musicians/me/accounting/{event_id} below.
api_router.include_router(musician_accounting.router)
api_router.include_router(health_monitor.router)
api_router.include_router(venues.router)
api_router.include_router(events.router)
api_router.include_router(planning.router)
api_router.include_router(bands.router)
api_router.include_router(band_invitations.router)  # NEW: Band invitations
api_router.include_router(badges.router)
api_router.include_router(push_notifications.router)
api_router.include_router(push.router)  # Build 152.9 — Emergent push (register + send helper)
api_router.include_router(cancellation.router)  # Build 152.13 — Cancellation flow (POST /cancel, /validate, GET /received/cancellation-requests)
api_router.include_router(friends.router)
api_router.include_router(plateaus.router)  # Build 217 — Plateaux musicaux
api_router.include_router(stage_alerts.router)
api_router.include_router(gear_ads.router)
api_router.include_router(musician_ads.router)
api_router.include_router(cron_routes.router)
api_router.include_router(reports.router)
api_router.include_router(analytics.router)
api_router.include_router(audit.router)  # NEW: Audit logging
api_router.include_router(online_status.router)
api_router.include_router(accounting.router, prefix="/accounting", tags=["Accounting"])
api_router.include_router(firebase_push.router)
api_router.include_router(chat.router)
api_router.include_router(config.router)
api_router.include_router(moderation.router)  # NEW: Moderation settings
api_router.include_router(moderation_settings.router)  # NEW: Admin moderation settings  
api_router.include_router(websocket.router)  # NEW: WebSocket  # NEW: Mobile app configuration

# Build 95.5 — Blog public (SEO + AdSense)
from routes import blog as blog_routes
api_router.include_router(blog_routes.router)

# Import files router
from routes import files
from routes import contact as contact_routes
api_router.include_router(contact_routes.router)
from routes import store as store_routes  # Build 302
api_router.include_router(store_routes.router)
from routes import apple_reports as apple_reports_routes  # Build 313
api_router.include_router(apple_reports_routes.router)
from routes import admin_backups as admin_backups_routes  # Build 318
api_router.include_router(admin_backups_routes.router)
from routes import admin_stripe_health as admin_stripe_health_routes  # Build 319
api_router.include_router(admin_stripe_health_routes.router)
from routes import admin_band_duplicates as admin_band_duplicates_routes  # Build 320
api_router.include_router(admin_band_duplicates_routes.router)
from routes import admin_test_accounts as admin_test_accounts_routes  # Build 322
api_router.include_router(admin_test_accounts_routes.router)
from routes import signup_gate as signup_gate_routes  # Build 324
api_router.include_router(signup_gate_routes.router)
from routes import broadcast as broadcast_routes  # Build 324q
api_router.include_router(broadcast_routes.router)
from routes import visits as visits_routes  # Build 324w
api_router.include_router(visits_routes.router)
from routes import performance_proposals as proposals_routes  # Build 325
api_router.include_router(proposals_routes.router)
from routes import guso as guso_routes  # Build 326 — Assistant GUSO
api_router.include_router(guso_routes.router)
from routes import organizer_events as organizer_events_routes  # Build 327 — festivals / associations
api_router.include_router(organizer_events_routes.router)
from routes import tech_sheets as tech_sheets_routes  # Build 324y
api_router.include_router(tech_sheets_routes.router)
from routes import waitlist as waitlist_routes  # Build 324b
api_router.include_router(waitlist_routes.router)
from routes import nearby_events as nearby_events_routes  # Build 320zt
api_router.include_router(nearby_events_routes.router)
from routes import admin_double_trials as admin_double_trials_routes  # Build 320zj
api_router.include_router(admin_double_trials_routes.router)
api_router.include_router(files.router)  # NEW: Public file proxy for Object Storage

# Stats endpoint for Landing page
@api_router.get("/stats/counts")
async def get_stats_counts():
    """Return public counts for the landing page"""
    nt = {"is_test_account": {"$ne": True}}  # Build 322 — comptes de test exclus
    musicians_count = await db.musicians.count_documents(nt)
    venues_count = await db.venues.count_documents(nt)
    # Build 320zk — inscrits par catégorie (bandeau communauté après les 200 premiers)
    registered = {r: await db.users.count_documents({"role": r, **nt}) for r in ("venue", "musician", "melomane")}
    return {"musicians": musicians_count, "venues": venues_count, "registered": registered}


@api_router.get("/stats/promo")
async def get_promo_stats():
    """Build 259 — places restantes sur les 200 premiers établissements (même règle que /payments/checkout)."""
    from utils.stripe_config import VENUE_EARLY_LIMIT, VENUE_TRIAL_DAYS
    from utils.venue_offer import registered_venues, early_offer_active
    taken = await registered_venues(db)  # Build 320zj — établissements inscrits
    is_available = await early_offer_active(db)  # Build 324d — interrupteur admin
    i = 0 if is_available else 1
    return {
        "total_venues": taken,
        "taken_slots": taken,
        "promo_limit": VENUE_EARLY_LIMIT,
        "remaining_slots": max(0, VENUE_EARLY_LIMIT - taken),
        "is_promo_available": is_available,
        "current_offer_months": VENUE_TRIAL_DAYS["monthly"][i] // 30,
        "current_offer_months_yearly": VENUE_TRIAL_DAYS["yearly"][i] // 30,
    }


@api_router.get("/stats/promo-musicians")
async def get_promo_musicians_stats():
    """Return promo offer stats for musicians (2 months free PRO for first 200)"""
    musicians_count = await db.musicians.count_documents({})
    remaining = max(0, 200 - musicians_count)
    is_available = musicians_count < 200
    
    return {
        "total_musicians": musicians_count,
        "promo_limit": 200,
        "remaining_slots": remaining,
        "is_promo_available": is_available,
        "free_months": 2 if is_available else 0,
        "description": "2 mois PRO gratuits" if is_available else "Offre terminée",
        # Features mises en avant dans la PromoBanner (pilotable côté backend, partagé web/mobile)
        "features": [
            {"icon": "🔎", "label": "Trouver une scène"},
            {"icon": "🏛️", "label": "Filtre GUSO"},
            {"icon": "🎤", "label": "Projet solo nommé"},
            {"icon": "💎", "label": "Badge PRO"}
        ]
    }

# Geocoding utility endpoint
@api_router.post("/geocode")
async def geocode_endpoint(data: dict):
    """Public endpoint for geocoding addresses"""
    return await geocode_address(data)

# Include main API router
app.include_router(api_router)

# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Jam Connexion API v2.0", "status": "healthy"}

# Health check endpoint (at root level for local testing)
@app.get("/health")
def health_check():
    return {"status": "healthy"}

# Health check endpoint under /api for external access through ingress
@app.get("/api/health")
def api_health_check():
    return {"status": "healthy"}

# Startup event
@app.on_event("startup")
async def startup_db_client():
    logger.info("Connected to MongoDB")
    try:
        from utils.guso_vault import migrate_public_guso_numbers
        from utils.db import db as _gdb
        logger.info(f"[guso] numéros migrés vers le coffre : {await migrate_public_guso_numbers(_gdb)}")
    except Exception as e:
        logger.error(f"[guso] migration échouée : {type(e).__name__}")
    
    # Initialize object storage
    try:
        from utils.storage import init_storage
        init_storage()
    except Exception as e:
        logger.warning(f"⚠️  Object storage init failed (non-critical): {e}")
    
    # Initialize Firebase (for mobile push notifications)
    try:
        from firebase_config import initialize_firebase
        if initialize_firebase():
            logger.info("✅ Firebase Cloud Messaging initialized")
        else:
            logger.warning("⚠️  Firebase not initialized (credentials missing). Mobile push notifications disabled.")
    except Exception as e:
        logger.warning(f"⚠️  Firebase init failed (non-critical): {e}")
    
    # Set database for Socket.IO (already mounted during app creation)
    try:
        from websocket import set_db as ws_set_db
        ws_set_db(db)
        logger.info("✅ WebSocket Socket.IO database connection configured")
    except Exception as e:
        logger.error(f"❌ WebSocket DB config failed: {e}")

    # Build 227 — Migration idempotente : chats de groupe des plateaux actifs
    try:
        n = await plateaus.backfill_plateau_conversations()
        logger.info(f"✅ Plateau group chats backfill: {n} created")
    except Exception as e:
        logger.error(f"❌ Plateau chats backfill failed: {e}")

    # Build 233 — accepts_plateaus sur créneaux ayant déjà des candidatures plateau
    try:
        from routes.planning import backfill_accepts_plateaus
        n = await backfill_accepts_plateaus()
        logger.info(f"✅ accepts_plateaus backfill: {n} slots updated")
    except Exception as e:
        logger.error(f"❌ accepts_plateaus backfill failed: {e}")

    # Build 237 — copies plateau_concert orphelines dans musician.concerts[]
    try:
        n = await plateaus.backfill_orphan_plateau_concert_copies()
        logger.info(f"✅ Orphan plateau concert copies purged: {n}")
    except Exception as e:
        logger.error(f"❌ Orphan concert copies purge failed: {e}")

    # Build 239 — concerts manquants pour candidatures acceptées à venir
    try:
        from routes.planning import backfill_missing_application_concerts
        n = await backfill_missing_application_concerts()
        logger.info(f"✅ Missing application concerts created: {n}")
    except Exception as e:
        logger.error(f"❌ Missing application concerts backfill failed: {e}")

    # Build 249 — index pour les compteurs de candidatures par créneau
    try:
        await db.applications.create_index("planning_slot_id")
        # Build 260 — index de lecture (aucune donnée modifiée)
        await db.planning_slots.create_index("id")
        await db.planning_slots.create_index([("venue_id", 1), ("date", 1)])
        await db.planning_slots.create_index([("is_open", 1), ("date", 1)])
        await db.applications.create_index([("musician_id", 1), ("status", 1)])
        await db.band_events.create_index([("band_id", 1), ("date", 1)])
        await db.conversations.create_index("participants.user_id")
        await db.trial_history.create_index("email_hash")
        await db.trial_history.create_index("user_id")
        await db.trial_history.create_index("card_fingerprint")
    except Exception as e:
        logger.error(f"❌ applications index failed: {e}")


    # Build 240 — titres « Concert <artiste> » pour concerts auto non renommés
    try:
        from routes.planning import rename_auto_concert_titles
        n = await rename_auto_concert_titles()
        logger.info(f"✅ Auto concert titles renamed: {n}")
    except Exception as e:
        logger.error(f"❌ Auto concert titles rename failed: {e}")

    # Build 242 — anciennes catégories d'artistes → types de projet
    try:
        from routes.planning import backfill_artist_categories
        n = await backfill_artist_categories()
        logger.info(f"✅ Artist categories migrated: {n} slots")
    except Exception as e:
        logger.error(f"❌ Artist categories migration failed: {e}")

    try:
        from utils.band_names import trim_band_names
        logger.info(f"✅ Band names trimmed: {await trim_band_names(db)}")
    except Exception as e:
        logger.error(f"❌ Band names trim failed: {e}")

    try:
        from utils.apple_reporting import ensure_indexes as _apple_idx
        await _apple_idx(apple_reports_routes.db)
    except Exception as e:
        logger.error(f"❌ Apple indexes failed: {e}")

    # Build 320 — un seul groupe par nom et par musicien (ne s'applique qu'aux groupes portant name_key)
    try:
        from utils.db import db as _db
        await _db.bands.create_index(
            [("leader_id", 1), ("name_key", 1)], unique=True, name="uniq_leader_band_name",
            partialFilterExpression={"name_key": {"$exists": True}},
        )
    except Exception as e:
        logger.error(f"❌ Bands unique index failed: {e}")

    # Build 311 — TVA 20 % incluse sur les prochaines factures des abonnements existants
    try:
        import asyncio as _aio
        from utils.stripe_config import backfill_subscriptions_vat
        async def _vat_backfill():
            try:
                logger.info(f"✅ VAT applied to {await _aio.to_thread(backfill_subscriptions_vat)} subscriptions")
            except Exception as e:
                logger.error(f"❌ VAT backfill failed: {e}")
        _aio.create_task(_vat_backfill())
    except Exception as e:
        logger.error(f"❌ VAT backfill scheduling failed: {e}")

    # Launch the health monitor daemon (pings critical endpoints every 5 min)
    try:
        import asyncio
        asyncio.create_task(health_monitor.health_monitor_loop())
        logger.info("✅ Health monitor daemon scheduled")
    except Exception as e:
        logger.error(f"❌ Health monitor scheduling failed: {e}")

# Shutdown event
@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
    logger.info("Disconnected from MongoDB")
