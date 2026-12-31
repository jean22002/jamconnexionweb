import { useState, useEffect, useCallback, useMemo, useRef } from "react";
import { Link } from "react-router-dom";
import axios from "axios";
import { NotificationsList } from "../components/NotificationsList";
import { MapContainer, TileLayer, Marker, Popup, Circle, Tooltip } from "react-leaflet";
import GuideModal from "../components/GuideModal";
import { useFirstVisitGuide } from "../hooks/useFirstVisitGuide";
import { MapController } from "../features/musician-dashboard/tabs/MapTab";
import { spreadOverlapping, PlacesCountBadge, totemIcon } from '../utils/mapSpread';
import { VenuePopupCard } from '../components/VenuePopupCard';
import { AloneTooltip } from '../components/map/AloneTooltip';
import { filterVenues, FitAll, ClickCloser, MapRef, zoomToVenue, VenueBottomCard, VenueTextSearch, CityNotFound, CitySearch, useStableStyles, ResetFiltersBtn, useSavedStyles, rememberCity, getLastCity, forgetLastCity, MapCollapseHeader, StyleFilterChips, fmtKm } from '../components/map/MapKit';
import { JcTiles, MapStyleToggle, useMapStyle } from '../components/map/JcTiles';
import L from "leaflet";
import '../features/musician-dashboard/tabs/MapTab.css';
import "leaflet/dist/leaflet.css";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Textarea } from "../components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../components/ui/tabs";
import { Slider } from "../components/ui/slider";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "../components/ui/dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../components/ui/select";
import { Sheet, SheetContent, SheetTrigger } from "../components/ui/sheet";
import LazyImage from "../components/LazyImage";
import NotificationPreferences from "../components/NotificationPreferences";
import OnlineStatusSelector from "../components/OnlineStatusSelector";
import BackgroundSyncSettings from "../components/BackgroundSyncSettings";
import { 
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "../components/ui/dropdown-menu";
import { MelomaneImageUpload } from "../components/ui/image-upload";
import { CityAutocomplete, reverseGeocode } from "../components/CityAutocomplete";
import VenuesTab from "../components/venues/VenuesTab";
import { NearbyEvents } from "../components/NearbyEvents";
import { NearbyAlertSettings } from "../components/NearbyAlertSettings";
import { 
  Music, MapPin, LogOut, User, Loader2, Bell, Menu, HelpCircle,
  Calendar as CalendarIcon, Check, Trash2, Heart, MessageSquare,
  Search, Radio, MapPinOff, Locate, X, ChevronDown, Home, Building2, Users as UsersIcon, Clock, Award, Trophy
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useUnreadMessages } from "../hooks/useUnreadMessages";
import { UnreadMessagesBadge } from "../components/UnreadMessagesBadge";
import { toast } from "sonner";
import { MUSIC_STYLES_LIST } from "../data/music-styles";
import { useNotifications } from "../hooks/useNotifications";
import { buildImageUrl } from "../utils/urlBuilder";
import DashboardNotification from "../components/DashboardNotification";
import AdBanner from "../components/AdBanner";
import AdConsentPreferences from "../components/AdConsentPreferences";
import { useAdConsent } from "../hooks/useAdConsent";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Venue marker icon
const venueIcon = totemIcon;

export default function MelomaneDashboard() {
  const [mapStyle, setMapStyle] = useMapStyle();
  const { user, token, logout } = useAuth();
  const [showGuideModal, setShowGuideModal] = useState(false);
  useFirstVisitGuide(user, () => setShowGuideModal(true));
  // Build 95.2 — Banner publicitaire mélomanes (gating RGPD via consent + non-venue)
  const { canShowAds } = useAdConsent(token);
  const shouldShowAd = canShowAds && user?.role === "melomane";
  
  // Hook pour les notifications push
  useNotifications(token, user);
  
  const [venues, setVenues] = useState([]);
  const [loading, setLoading] = useState(true);
  const [profile, setProfile] = useState(null);
  const [editingProfile, setEditingProfile] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const unreadMessagesCount = useUnreadMessages(token);
  const [participations, setParticipations] = useState([]);
  const [activeTab, setActiveTab] = useState(() => {
    // Restaurer le dernier onglet depuis localStorage
    const savedTab = localStorage.getItem('melomane_activeTab');
    return savedTab || "map";
  });
  
  // Sauvegarder l'onglet actif dans localStorage à chaque changement
  useEffect(() => {
    localStorage.setItem('melomane_activeTab', activeTab);
  }, [activeTab]);
  
  const [mapCenter, setMapCenter] = useState([46.603354, 1.888334]);
  
  // Geo and search states
  const [searchRadius, setSearchRadius] = useState(50);
  const [searchCity, setSearchCity] = useState("");
  const [geoPosition, setGeoPosition] = useState(null);
  const [geoEnabled, setGeoEnabled] = useState(false);
  const [geoLoading, setGeoLoading] = useState(false);
  const [geoError, setGeoError] = useState(null);
  const [searchedCenter, setSearchedCenter] = useState(null);
  const [searchingCity, setSearchingCity] = useState(false);
  const [showRadiusCircle, setShowRadiusCircle] = useState(true);
  
  // Subscription state for Connexions tab
  const [subscriptions, setSubscriptions] = useState([]);
  
  const [profileForm, setProfileForm] = useState({
    pseudo: "",
    bio: "",
    city: "",
    region: "",
    postal_code: "",
    favorite_styles: [],
    profile_picture: "",
    notifications_enabled: true,
    notification_radius_km: 50
  });

  const fetchVenues = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/venues`);
      
      // Transform image URLs before setting state using buildImageUrl
      const venuesWithFullUrls = response.data.map(venue => ({
        ...venue,
        profile_image: venue.profile_image ? buildImageUrl(venue.profile_image) : "",
        cover_image: venue.cover_image ? buildImageUrl(venue.cover_image) : ""
      }));
      
      setVenues(venuesWithFullUrls);
      
    } catch (error) {
      console.error("Error fetching venues:", error);
    } finally {
      setLoading(false);
    }
  }, [searchRadius]); // FIXED: Don't depend on geoPosition to prevent loops
  
  // Fonction pour calculer la distance entre deux points GPS
  const calculateDistance = (lat1, lon1, lat2, lon2) => {
    const R = 6371; // Rayon de la Terre en km
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLon = (lon2 - lon1) * Math.PI / 180;
    const a = 
      Math.sin(dLat/2) * Math.sin(dLat/2) +
      Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
      Math.sin(dLon/2) * Math.sin(dLon/2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
    return R * c;
  };

  // Build 323k — ville recherchée (prioritaire) ou position GPS = centre du rayon
  const refPoint = searchedCenter || geoPosition;
  const nearbyVenues = useMemo(() => {
    if (!refPoint) return [];
    return venues
      .filter(v => v.latitude && v.longitude)
      .map(v => ({ ...v, distance_km: calculateDistance(refPoint.latitude, refPoint.longitude, v.latitude, v.longitude).toFixed(1) }))
      .filter(v => parseFloat(v.distance_km) <= searchRadius)
      .sort((a, b) => parseFloat(a.distance_km) - parseFloat(b.distance_km));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [venues, refPoint, searchRadius]);

  const [venueQuery, setVenueQuery] = useState('');
  const [mapStyles, setMapStyles] = useSavedStyles('jc-map-styles-melomane');
  const [activeVenue, setActiveVenue] = useState(null);
  const [cityNotFound, setCityNotFound] = useState(false);
  const [mapOpen, setMapOpen] = useState(() => localStorage.getItem('melomane-map-open') !== '0');
  const mapRef = useRef(null);
  const allMapStyles = useStableStyles(venues);
  const shownVenues = useMemo(() => filterVenues(
    mapStyles.length ? venues.filter((v) => (v.music_styles || []).some((st) => mapStyles.includes(st.trim().charAt(0).toUpperCase() + st.trim().slice(1).toLowerCase()))) : venues,
    { query: venueQuery, refPoint, radiusKm: searchRadius }), [venues, mapStyles, venueQuery, refPoint, searchRadius]);
  const spread = useMemo(() => spreadOverlapping(shownVenues), [shownVenues]);
  // « Centrer » : on oublie la ville, la position GPS est relue
  useEffect(() => {
    const last = getLastCity();
    if (last) { setSearchCity(last.name); setSearchedCenter(last); setMapCenter([last.latitude, last.longitude]); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const centerOnMe = () => {
    forgetLastCity();
    setSearchedCenter(null);
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition((p) => {
      const pos = { latitude: p.coords.latitude, longitude: p.coords.longitude, accuracy: p.coords.accuracy };
      setGeoPosition(pos); setGeoEnabled(true); setMapCenter([pos.latitude, pos.longitude]);
    }, () => geoPosition && setMapCenter([geoPosition.latitude, geoPosition.longitude]), { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 });
  };

  const handleSearchCity = async () => {
    if (!searchCity.trim()) return;
    setSearchingCity(true);
    try {
      const qs = new URLSearchParams({ q: searchCity.trim(), format: 'json', limit: '1', countrycodes: 'fr' });
      const res = await fetch(`https://nominatim.openstreetmap.org/search?${qs}`, { credentials: 'omit', headers: { 'Accept-Language': 'fr' } });
      const data = res.ok ? await res.json() : [];
      if (data.length) {
        const found = { latitude: parseFloat(data[0].lat), longitude: parseFloat(data[0].lon), name: data[0].display_name.split(',')[0] };
        rememberCity(found);
        setSearchedCenter(found);
        setMapCenter([found.latitude, found.longitude]);
        setCityNotFound(false);
      } else {
        setCityNotFound(true);
      }
    } catch (e) {
      toast.error("Erreur lors de la recherche");
    } finally {
      setSearchingCity(false);
    }
  };


  const fetchProfile = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/melomanes/me`, { 
        headers: { Authorization: `Bearer ${token}` } 
      });
      setProfile(response.data);
      
      // NEW: Use refactored buildImageUrl utility
      const profile_picture_url = buildImageUrl(response.data.profile_picture);
      
      setProfileForm({
        pseudo: response.data.pseudo || "",
        bio: response.data.bio || "",
        city: response.data.city || "",
        region: response.data.region || "",
        postal_code: response.data.postal_code || "",
        favorite_styles: response.data.favorite_styles || [],
        profile_picture: profile_picture_url,
        notifications_enabled: response.data.notifications_enabled ?? true,
        notification_radius_km: response.data.notification_radius_km || 50
      });
    } catch (error) {
      if (error.response?.status === 404) {
        setEditingProfile(true);
      }
    }
  }, [token]);

  const fetchNotifications = useCallback(async () => {
    try {
      const [notifsRes, countRes] = await Promise.all([
        axios.get(`${API}/notifications`, { headers: { Authorization: `Bearer ${token}` } }),
        axios.get(`${API}/notifications/unread/count`, { headers: { Authorization: `Bearer ${token}` } })
      ]);
      setNotifications(notifsRes.data);
      setUnreadCount(countRes.data.count);
    } catch (error) {
      console.error("Error:", error);
    }
  }, [token]);

  const fetchParticipations = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/melomanes/me/participations`, { 
        headers: { Authorization: `Bearer ${token}` } 
      });
      // Only keep active participations
      const activeParticipations = (response.data || []).filter(p => p.active !== false);
      setParticipations(activeParticipations);
    } catch (error) {
      console.error("Error fetching participations:", error);
    }
  }, [token]);
  
  const fetchSubscriptions = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/my-subscriptions`, { 
        headers: { Authorization: `Bearer ${token}` } 
      });
      
      // Enrichir avec les données des venues
      const enrichedSubs = await Promise.all(
        response.data.map(async (sub) => {
          try {
            const venueRes = await axios.get(`${API}/venues/${sub.venue_id}`);
            return {
              ...sub,
              venue_name: venueRes.data.name,
              city: venueRes.data.city,
              venue_image: buildImageUrl(venueRes.data.profile_image)
            };
          } catch (err) {
            return sub;
          }
        })
      );
      
      setSubscriptions(enrichedSubs);
    } catch (error) {
      console.error("Error fetching subscriptions:", error);
    }
  }, [token]);

  useEffect(() => {
    fetchVenues();
    fetchProfile();
    fetchNotifications();
    fetchParticipations();
    fetchSubscriptions();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []); // FIXED: Empty dependency array - run only once on mount

  // Polling pour rafraîchir les notifications toutes les 30 secondes (réduit de 15s à 30s)
  useEffect(() => {
    if (!token) return;
    
    const notificationInterval = setInterval(() => {
      fetchNotifications();
    }, 30000); // 30 secondes au lieu de 15
    
    return () => clearInterval(notificationInterval);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]); // FIXED: Don't add fetchNotifications as dependency
  
  // Écouter l'événement de nouvelle notification pour rafraîchir immédiatement
  useEffect(() => {
    const handleNewNotification = () => {
      console.log('🔔 Événement nouvelle notification reçu - Rafraîchissement immédiat');
      fetchNotifications();
    };
    
    window.addEventListener('new-notification-received', handleNewNotification);
    
    return () => {
      window.removeEventListener('new-notification-received', handleNewNotification);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);
  
  // Handlers for subscriptions
  const handleSubscribe = async (venueId) => {
    try {
      await axios.post(`${API}/subscribe/${venueId}`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success("Vous êtes maintenant connecté à cet établissement");
      fetchSubscriptions(); // Refresh subscriptions
    } catch (error) {
      console.error("Error subscribing:", error);
      toast.error("Erreur lors de la connexion");
    }
  };
  
  const handleUnsubscribe = async (venueId) => {
    try {
      await axios.delete(`${API}/unsubscribe/${venueId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success("Vous êtes déconnecté de cet établissement");
      fetchSubscriptions(); // Refresh subscriptions
    } catch (error) {
      console.error("Error unsubscribing:", error);
      toast.error("Erreur lors de la déconnexion");
    }
  };

  const handleSaveProfile = async () => {
    try {
      // Validation
      if (!profileForm.pseudo || profileForm.pseudo.trim() === "") {
        toast.error("Le pseudo est obligatoire");
        return;
      }
      
      const method = profile ? "put" : "post";
      const endpoint = profile ? `${API}/melomanes/me` : `${API}/melomanes/`;
      
      // Préparer les données avec normalisation d'URL
      const profileData = { ...profileForm };
      
      // Normalize profile_picture URL
      if (profileData.profile_picture) {
        let normalizedUrl = profileData.profile_picture;
        if (normalizedUrl.includes(process.env.REACT_APP_BACKEND_URL)) {
          normalizedUrl = normalizedUrl.replace(process.env.REACT_APP_BACKEND_URL, '');
        }
        normalizedUrl = normalizedUrl.replace(/\/api\/api\//, '/api/');
        if (!normalizedUrl.startsWith('/api/uploads')) {
          normalizedUrl = normalizedUrl.replace(/^\/?(uploads\/)/, '/api/uploads/');
        }
        profileData.profile_picture = normalizedUrl;
      }
      
      // Log pour debug
      console.log('Saving profile with method:', method);
      console.log('Profile data:', profileData);
      console.log('Endpoint:', endpoint);
      
      const response = await axios[method](endpoint, profileData, { 
        headers: { Authorization: `Bearer ${token}` } 
      });
      
      console.log('Save response:', response.data);
      toast.success("Profil mis à jour!");
      
      // Update profile state with the response
      setProfile(response.data);
      
      // NEW: Use refactored buildImageUrl utility
      const saved_profile_picture = buildImageUrl(response.data.profile_picture);
      
      // Update profileForm with complete URL from backend response
      setProfileForm(prev => ({
        ...prev,
        profile_picture: saved_profile_picture
      }));
      
      console.log('✅ Profile updated. Image saved:', {
        profile_picture: saved_profile_picture
      });
      
      setEditingProfile(false);
    } catch (error) {
      console.error('Save error:', error.response?.data || error.message);
      const errorMsg = error.response?.data?.detail || error.message || "Erreur lors de la sauvegarde";
      toast.error(errorMsg);
    }
  };

  const markAllRead = async () => {
    setUnreadCount(0); // pastille retirée dès l'ouverture
    try {
      await axios.put(`${API}/notifications/read-all`, {}, { 
        headers: { Authorization: `Bearer ${token}` } 
      });
      fetchNotifications();
    } catch (error) {
      console.error(error);
    }
  };

  const addToFavoriteStyles = (style) => {
    if (style && !profileForm.favorite_styles.includes(style)) {
      setProfileForm({ 
        ...profileForm, 
        favorite_styles: [...profileForm.favorite_styles, style] 
      });
    }
  };

  const removeFromFavoriteStyles = (style) => {
    setProfileForm({ 
      ...profileForm, 
      favorite_styles: profileForm.favorite_styles.filter(s => s !== style) 
    });
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background" data-testid="melomane-dashboard">
      <GuideModal isOpen={showGuideModal} onClose={() => setShowGuideModal(false)} userRole="melomane" />
      {/* Dashboard Notifications */}
      <DashboardNotification />
      
      {/* Header */}
      <header className="sticky top-0 z-50 glassmorphism">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-2">
              <img src="/logo-jamconnexion.png" alt="Jam Connexion" className="w-10 h-10 rounded-full object-cover shrink-0 shadow-[0_0_12px_rgba(168,85,247,0.45)]" data-testid="brand-logo" />
              <span className="font-heading font-bold text-xl text-gradient whitespace-nowrap md:hidden lg:inline">Jam Connexion</span>
            </div>
            
            {/* Desktop Navigation */}
            <div className="hidden md:flex items-center gap-1 lg:gap-4">
              {/* Leaderboard */}
              <Link to="/leaderboard">
                <Button variant="ghost" className="relative">
                  <Trophy className="w-5 h-5" />
                </Button>
              </Link>

              {/* Badges */}
              <Link to="/badges">
                <Button variant="ghost" className="relative">
                  <Award className="w-5 h-5" />
                </Button>
              </Link>

              {/* Messages */}
              <Link to="/messages-improved" data-testid="messages-nav-link">
                <Button variant="ghost" className="relative">
                  <MessageSquare className="w-5 h-5" />
                  <UnreadMessagesBadge count={unreadMessagesCount} />
                </Button>
              </Link>

              {/* Notifications */}
              <Dialog onOpenChange={(open) => {
                if (open && unreadCount > 0) {
                  markAllRead();
                }
              }}>
                <DialogTrigger asChild>
                  <Button variant="ghost" className="relative" data-testid="notifications-btn">
                    <Bell className="w-5 h-5" />
                    {unreadCount > 0 && (
                      <span className="absolute -top-1 -right-1 w-5 h-5 bg-destructive rounded-full text-xs flex items-center justify-center">
                        {unreadCount}
                      </span>
                    )}
                  </Button>
                </DialogTrigger>
                <DialogContent className="glassmorphism border-white/10 max-w-md max-h-[80vh] overflow-y-auto">
                  <DialogHeader>
                    <div className="flex items-center justify-between">
                      <DialogTitle className="font-heading">Notifications</DialogTitle>
                      <div className="flex gap-2">
                        <Button variant="ghost" size="sm" onClick={markAllRead}>
                          <Check className="w-4 h-4 mr-1" />
                          Tout lire
                        </Button>
                        <Button 
                          variant="ghost" 
                          size="sm" 
                          onClick={async () => {
                            if (!window.confirm("Êtes-vous sûr de vouloir effacer toutes les notifications ?")) return;
                            try {
                              await axios.delete(`${API}/notifications`, { headers: { Authorization: `Bearer ${token}` } });
                              toast.success("Toutes les notifications ont été effacées");
                              fetchNotifications();
                            } catch (error) {
                              console.error("Error deleting notifications:", error);
                              toast.error("Erreur lors de la suppression");
                            }
                          }}
                          className="text-red-400 hover:text-red-500"
                        >
                          <Trash2 className="w-4 h-4 mr-1" />
                          Tout effacer
                        </Button>
                      </div>
                    </div>
                  </DialogHeader>
                  <NotificationsList notifications={notifications} token={token} onChanged={fetchNotifications} onNavigate={null} />
                </DialogContent>
              </Dialog>

              {/* Profile */}
              <Button variant="ghost" size="icon" onClick={() => setShowGuideModal(true)} title="Guide d'utilisation" aria-label="Guide d'utilisation" data-testid="melomane-guide-btn">
                <HelpCircle className="w-5 h-5" />
              </Button>
              <Dialog open={editingProfile} onOpenChange={setEditingProfile}>
                <DialogTrigger asChild>
                  <Button variant="ghost" className="gap-2" data-testid="profile-btn">
                    {profile?.profile_picture ? (
                      <LazyImage 
                        src={profile.profile_picture} 
                        alt={profile.username} 
                        className="w-8 h-8 rounded-full object-cover" 
                      />
                    ) : (
                      <User className="w-5 h-5" />
                    )}
                    Mon Profil
                  </Button>
                </DialogTrigger>
                <DialogContent className="glassmorphism border-white/10 max-w-2xl max-h-[90vh] overflow-y-auto">
                  <DialogHeader>
                    <DialogTitle className="font-heading">Mon Profil Mélomane</DialogTitle>
                  </DialogHeader>
                  
                  <div className="space-y-4 mt-4">
                    <div className="space-y-2">
                      <Label>Photo de profil</Label>
                      <MelomaneImageUpload
                        value={profileForm.profile_picture}
                        onChange={(url) => {
                          console.log('📸 Melomane profile picture updated:', url);
                          setProfileForm(prev => ({ ...prev, profile_picture: url }));
                        }}
                        token={token}
                      />
                    </div>

                    <div className="space-y-2">
                      <Label>Pseudo</Label>
                      <Input 
                        value={profileForm.pseudo} 
                        onChange={(e) => setProfileForm({ ...profileForm, pseudo: e.target.value })} 
                        className="bg-black/20 border-white/10" 
                        data-testid="profile-pseudo" 
                      />
                    </div>
                    
                    <div className="space-y-2">
                      <Label>Bio</Label>
                      <Textarea 
                        value={profileForm.bio} 
                        onChange={(e) => setProfileForm({ ...profileForm, bio: e.target.value })} 
                        className="bg-black/20 border-white/10" 
                        rows={3} 
                      />
                    </div>

                    <div className="space-y-2">
                      <CityAutocomplete
                        value={profileForm.city}
                        onSelect={(cityData) => {
                          setProfileForm({
                            ...profileForm,
                            city: cityData.city,
                            postal_code: cityData.postalCode,
                            region: cityData.region
                          });
                        }}
                        label="Ville"
                        placeholder="Ex: Paris"
                      />
                      <Button
                        type="button"
                        onClick={async () => {
                          if (!navigator.geolocation) {
                            toast.error("Géolocalisation non supportée");
                            return;
                          }
                          toast.info("Localisation en cours...");
                          navigator.geolocation.getCurrentPosition(
                            async (position) => {
                              const cityData = await reverseGeocode(position.coords.latitude, position.coords.longitude);
                              if (cityData) {
                                setProfileForm({
                                  ...profileForm,
                                  city: cityData.city,
                                  postal_code: cityData.postalCode,
                                  region: cityData.region
                                });
                                toast.success(`📍 Localisé à ${cityData.city} !`);
                              }
                            },
                            () => toast.error("Erreur de localisation")
                          );
                        }}
                        variant="outline"
                        className="w-full border-white/20"
                        size="sm"
                      >
                        📍 Ma position
                      </Button>
                    </div>

                    <div className="space-y-2">
                      <Label>Styles musicaux préférés</Label>
                      <Select onValueChange={addToFavoriteStyles}>
                        <SelectTrigger className="bg-black/20 border-white/10">
                          <SelectValue placeholder="Sélectionnez un style" />
                        </SelectTrigger>
                        <SelectContent className="bg-background border-white/10 max-h-[300px]">
                          {MUSIC_STYLES_LIST.map((style) => (
                            <SelectItem key={style} value={style}>{style}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <div className="flex flex-wrap gap-2">
                        {profileForm.favorite_styles.map((style, i) => (
                          <span key={i} className="px-3 py-1 bg-primary/20 rounded-full text-sm flex items-center gap-1">
                            {style}
                            <button onClick={() => removeFromFavoriteStyles(style)}>
                              <Trash2 className="w-3 h-3" />
                            </button>
                          </span>
                        ))}
                      </div>
                    </div>

                    <div className="space-y-2">
                      <Label>Rayon de notification (km)</Label>
                      <Input 
                        type="number" 
                        value={profileForm.notification_radius_km} 
                        onChange={(e) => setProfileForm({ ...profileForm, notification_radius_km: parseFloat(e.target.value) })} 
                        className="bg-black/20 border-white/10" 
                      />
                    </div>

                    {/* Account Management Section */}
                    <div className="space-y-4 p-4 border-2 border-red-500/20 rounded-xl">
                      <h4 className="font-medium text-red-400">Gestion du compte</h4>
                      
                      {/* Suspend Account */}
                      <div className="flex items-start justify-between gap-4 p-4 bg-orange-500/10 rounded-lg border border-orange-500/20">
                        <div>
                          <p className="font-medium mb-1">Suspendre mon compte</p>
                          <p className="text-xs text-muted-foreground">
                            Suspendre temporairement pour 60 jours. Réactivation possible à tout moment.
                          </p>
                        </div>
                        <Dialog>
                          <DialogTrigger asChild>
                            <Button variant="outline" size="sm" className="rounded-full border-orange-500/50 hover:bg-orange-500/20">
                              <Clock className="w-4 h-4 mr-2" />
                              Suspendre
                            </Button>
                          </DialogTrigger>
                          <DialogContent className="glassmorphism border-white/10">
                            <DialogHeader>
                              <DialogTitle className="text-orange-400">Suspendre mon compte</DialogTitle>
                            </DialogHeader>
                            <div className="space-y-4">
                              <div className="p-4 bg-orange-500/10 rounded-lg border border-orange-500/20">
                                <h4 className="font-semibold mb-2">⚠️ Attention</h4>
                                <ul className="text-sm space-y-2 text-muted-foreground">
                                  <li>• Compte suspendu pour 60 jours maximum</li>
                                  <li>• Profil non visible pendant cette période</li>
                                  <li>• Réactivation possible à tout moment</li>
                                </ul>
                              </div>
                              <div className="flex gap-2 justify-end">
                                <DialogTrigger asChild>
                                  <Button variant="outline" className="rounded-full">Annuler</Button>
                                </DialogTrigger>
                                <Button
                                  className="bg-orange-500 hover:bg-orange-600 rounded-full"
                                  onClick={async () => {
                                    try {
                                      await axios.post(`${API}/account/suspend`, {}, { 
                                        headers: { Authorization: `Bearer ${token}` } 
                                      });
                                      toast.success("Compte suspendu pour 60 jours");
                                      setTimeout(() => logout(), 2000);
                                    } catch (error) {
                                      toast.error("Erreur lors de la suspension");
                                    }
                                  }}
                                >
                                  Confirmer
                                </Button>
                              </div>
                            </div>
                          </DialogContent>
                        </Dialog>
                      </div>

                      {/* Delete Account */}
                      <div className="flex items-start justify-between gap-4 p-4 bg-red-500/10 rounded-lg border border-red-500/20">
                        <div>
                          <p className="font-medium mb-1">Supprimer mon compte</p>
                          <p className="text-xs text-muted-foreground">
                            Suppression définitive et irréversible de toutes vos données.
                          </p>
                        </div>
                        <Dialog>
                          <DialogTrigger asChild>
                            <Button variant="outline" size="sm" className="rounded-full border-red-500/50 hover:bg-red-500/20">
                              <Trash2 className="w-4 h-4 mr-2" />
                              Supprimer
                            </Button>
                          </DialogTrigger>
                          <DialogContent className="glassmorphism border-white/10">
                            <DialogHeader>
                              <DialogTitle className="text-red-400">Supprimer mon compte</DialogTitle>
                            </DialogHeader>
                            <div className="space-y-4">
                              <div className="p-4 bg-red-500/10 rounded-lg border border-red-500/20">
                                <h4 className="font-semibold mb-2">🚨 Action irréversible</h4>
                                <ul className="text-sm space-y-2 text-muted-foreground">
                                  <li>• Toutes vos données seront supprimées</li>
                                  <li>• Vos participations seront perdues</li>
                                  <li>• Vos connexions seront effacées</li>
                                  <li>• Cette action ne peut pas être annulée</li>
                                </ul>
                              </div>
                              <div className="flex gap-2 justify-end">
                                <DialogTrigger asChild>
                                  <Button variant="outline" className="rounded-full">Annuler</Button>
                                </DialogTrigger>
                                <Button
                                  className="bg-red-500 hover:bg-red-600 rounded-full"
                                  onClick={async () => {
                                    try {
                                      await axios.delete(`${API}/account/delete`, { 
                                        headers: { Authorization: `Bearer ${token}` } 
                                      });
                                      toast.success("Compte supprimé définitivement");
                                      setTimeout(() => logout(), 2000);
                                    } catch (error) {
                                      toast.error("Erreur lors de la suppression");
                                    }
                                  }}
                                >
                                  Confirmer la suppression
                                </Button>
                              </div>
                            </div>
                          </DialogContent>
                        </Dialog>
                      </div>
                    </div>

                    <Button 
                      onClick={handleSaveProfile} 
                      className="w-full bg-primary hover:bg-primary/90 rounded-full"
                    >
                      Sauvegarder
                    </Button>
                  </div>
                </DialogContent>
              </Dialog>

              <Button variant="ghost" onClick={logout} className="text-destructive hover:text-destructive/80" data-testid="logout-btn">
                <LogOut className="w-4 h-4" />
              </Button>
            </div>

            {/* Mobile Navigation - Hamburger Menu */}
            <div className="flex md:hidden items-center gap-2">
              {/* Notifications visible on mobile */}
              <Dialog onOpenChange={(open) => {
                if (open && unreadCount > 0) {
                  markAllRead();
                }
              }}>
                <DialogTrigger asChild>
                  <Button variant="ghost" size="sm" className="relative">
                    <Bell className="w-5 h-5" />
                    {unreadCount > 0 && (
                      <span className="absolute -top-1 -right-1 w-4 h-4 bg-destructive rounded-full text-xs flex items-center justify-center">
                        {unreadCount > 9 ? '9+' : unreadCount}
                      </span>
                    )}
                  </Button>
                </DialogTrigger>
                <DialogContent className="glassmorphism border-white/10 max-w-[95vw] max-h-[80vh] overflow-y-auto">
                  <DialogHeader>
                    <div className="flex items-center justify-between">
                      <DialogTitle className="font-heading">Notifications</DialogTitle>
                      <div className="flex gap-2">
                        <Button variant="ghost" size="sm" onClick={markAllRead}>
                          <Check className="w-4 h-4" />
                        </Button>
                        <Button 
                          variant="ghost" 
                          size="sm" 
                          onClick={async () => {
                            if (!window.confirm("Effacer tout ?")) return;
                            try {
                              await axios.delete(`${API}/notifications`, { headers: { Authorization: `Bearer ${token}` } });
                              toast.success("Effacé");
                              fetchNotifications();
                            } catch (error) {
                              toast.error("Erreur");
                            }
                          }}
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  </DialogHeader>
                  <NotificationsList notifications={notifications} token={token} onChanged={fetchNotifications} onNavigate={null} />
                </DialogContent>
              </Dialog>

              {/* Hamburger Menu */}
              <Sheet>
                <SheetTrigger asChild>
                  <Button variant="ghost" size="sm">
                    <Menu className="w-6 h-6" />
                  </Button>
                </SheetTrigger>
                <SheetContent side="right" className="w-[300px] sm:w-[400px] glassmorphism border-white/10">
                  <div className="flex flex-col gap-4 mt-6">
                    <Link to="/leaderboard" className="flex items-center gap-3 p-3 hover:bg-primary/10 rounded-lg transition-colors">
                      <Trophy className="w-5 h-5 text-primary" />
                      <span className="font-medium">Trophées</span>
                    </Link>

                    <Link to="/badges" className="flex items-center gap-3 p-3 hover:bg-primary/10 rounded-lg transition-colors">
                      <Award className="w-5 h-5 text-primary" />
                      <span className="font-medium">Badges</span>
                    </Link>

                    <Link to="/messages-improved" data-testid="messages-mobile-link" className="flex items-center gap-3 p-3 hover:bg-primary/10 rounded-lg transition-colors">
                      <MessageSquare className="w-5 h-5 text-primary" />
                      <span className="font-medium">Messages</span>
                      {unreadMessagesCount > 0 && <span data-testid="unread-messages-mobile-count" className="ml-auto text-red-500 font-bold text-sm">{unreadMessagesCount}</span>}
                    </Link>

                    <button onClick={() => setTimeout(() => setShowGuideModal(true), 100)} data-testid="melomane-guide-mobile-btn"
                      className="flex items-center gap-3 p-3 hover:bg-primary/10 rounded-lg transition-colors text-left w-full">
                      <HelpCircle className="w-5 h-5 text-primary" />
                      <span className="font-medium">Guide d'utilisation</span>
                    </button>

                    <div className="border-t border-white/10 my-2"></div>

                    {/* Profile Edit Button - Opens the existing profile dialog */}
                    <button 
                      onClick={() => {
                        // Close the sheet first, then open the profile dialog
                        setTimeout(() => setEditingProfile(true), 100);
                      }}
                      className="flex items-center gap-3 p-3 hover:bg-primary/10 rounded-lg transition-colors text-left w-full"
                    >
                      <User className="w-5 h-5 text-primary" />
                      <span className="font-medium">Mon Profil</span>
                    </button>

                    <button 
                      onClick={logout} 
                      className="flex items-center gap-3 p-3 hover:bg-destructive/10 rounded-lg transition-colors text-destructive"
                    >
                      <LogOut className="w-5 h-5" />
                      <span className="font-medium">Déconnexion</span>
                    </button>
                  </div>
                </SheetContent>
              </Sheet>
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="mb-8">
          <h1 className="font-heading font-bold text-3xl mb-2">
            Bienvenue, <span className="text-gradient">{user?.name}</span>!
          </h1>
          <p className="text-muted-foreground">Découvrez les événements musicaux près de chez vous</p>
        </div>

        <NearbyEvents />

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="flex w-full overflow-x-auto bg-muted/50 rounded-full p-1 mb-6 gap-1 scrollbar-thin scrollbar-thumb-primary/50 scrollbar-track-transparent">
            <TabsTrigger value="map" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">Carte</TabsTrigger>
            <TabsTrigger value="participations" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">
              Mes Participations ({participations.length})
            </TabsTrigger>
            <TabsTrigger value="etablissements" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">Établissements</TabsTrigger>
            <TabsTrigger value="connexions" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">Connexions</TabsTrigger>
            <TabsTrigger value="settings" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">Paramètres</TabsTrigger>
          </TabsList>

          {/* Map Tab */}
          <TabsContent value="map">
            <MapCollapseHeader title="Carte des établissements" count={spread.length} open={mapOpen}
              onToggle={() => { localStorage.setItem('melomane-map-open', mapOpen ? '0' : '1'); setMapOpen(!mapOpen); }} />
            {mapOpen && (<>
            <div className="glassmorphism rounded-xl p-4 mb-6 space-y-3 relative z-30">
              <VenueTextSearch value={venueQuery} onChange={setVenueQuery} resultCount={shownVenues.length} results={shownVenues} testId="melomane-venue-search" />
              <CitySearch value={searchCity} onChange={(v) => { setSearchCity(v); setCityNotFound(false); }} onSearch={handleSearchCity} active={!!searchedCenter} activeName={searchedCenter?.name} homeCity={profile?.city} homePostal={profile?.postal_code}
                loading={searchingCity} testId="melomane-search-city"
                onPick={(c) => { setSearchCity(c.name); setCityNotFound(false); setSearchedCenter(c); setMapCenter([c.latitude, c.longitude]); }}
                onClear={() => { forgetLastCity(); setSearchCity(''); setCityNotFound(false); setSearchedCenter(null); if (geoPosition) setMapCenter([geoPosition.latitude, geoPosition.longitude]); }} />
              <CityNotFound show={cityNotFound} />
            </div>
            {/* Geolocation Controls */}
            <div className="glassmorphism rounded-xl p-4 mb-6">
              <div className="flex flex-col md:flex-row items-start md:items-center gap-4">
                {/* Status & Toggle */}
                <div className="flex items-center gap-3">
                  <Button 
                    onClick={() => {
                      if (!geoEnabled) {
                        setGeoLoading(true);
                        setGeoError(null);
                        if (navigator.geolocation) {
                          // Options pour améliorer la précision
                          const options = {
                            enableHighAccuracy: true,
                            timeout: 10000,
                            maximumAge: 0
                          };
                          
                          navigator.geolocation.getCurrentPosition(
                            (position) => {
                              const pos = {
                                latitude: position.coords.latitude,
                                longitude: position.coords.longitude,
                                accuracy: position.coords.accuracy
                              };
                              setGeoPosition(pos);
                              setGeoEnabled(true);
                              setMapCenter([pos.latitude, pos.longitude]);
                              setGeoLoading(false);
                              toast.success("Géolocalisation activée");
                            },
                            (error) => {
                              let errorMsg = "Erreur de géolocalisation";
                              switch(error.code) {
                                case error.PERMISSION_DENIED:
                                  errorMsg = "Permission refusée. Autorisez la géolocalisation dans votre navigateur.";
                                  break;
                                case error.POSITION_UNAVAILABLE:
                                  errorMsg = "Position indisponible. Vérifiez votre connexion GPS.";
                                  break;
                                case error.TIMEOUT:
                                  errorMsg = "Délai dépassé. Réessayez.";
                                  break;
                                default:
                                  errorMsg = "Erreur inconnue de géolocalisation.";
                              }
                              setGeoError(errorMsg);
                              setGeoLoading(false);
                              toast.error(errorMsg);
                            },
                            options
                          );
                        } else {
                          const msg = "Géolocalisation non supportée par votre navigateur";
                          setGeoError(msg);
                          setGeoLoading(false);
                          toast.error(msg);
                        }
                      } else {
                        setGeoEnabled(false);
                        setGeoPosition(null);
                        toast.info("Géolocalisation désactivée");
                      }
                    }}
                    variant={geoEnabled ? "default" : "outline"}
                    className={`rounded-full gap-2 ${geoEnabled ? 'bg-green-500 hover:bg-green-600' : 'border-white/20'}`}
                  >
                    {geoEnabled ? (
                      <>
                        <Radio className="w-4 h-4 animate-pulse" />
                        GPS Actif
                      </>
                    ) : (
                      <>
                        <MapPinOff className="w-4 h-4" />
                        GPS Inactif
                      </>
                    )}
                  </Button>
                  
                  {geoLoading && (
                    <div className="flex items-center gap-2 text-muted-foreground text-sm">
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Localisation...
                    </div>
                  )}
                </div>

                {/* Center on user */}
                {(geoEnabled || searchedCenter) && (
                  <Button onClick={centerOnMe} variant="outline" className="rounded-full gap-2 border-white/20" data-testid="melomane-center-btn">
                    <Locate className="w-4 h-4" />
                    Centrer
                  </Button>
                )}

                {/* Radius Control */}
                <div className="flex-1 flex items-center gap-4">
                  <Label className="text-sm whitespace-nowrap">Rayon: {searchRadius}km</Label>
                  <Slider
                    value={[searchRadius]}
                    onValueChange={([value]) => setSearchRadius(value)}
                    min={5}
                    max={100}
                    step={5}
                    className="w-32 md:w-48"
                  />
                </div>

              </div>

              {/* Error message */}
              {geoError && (
                <div className="mt-3 p-3 bg-destructive/20 rounded-lg text-destructive text-sm">
                  {geoError}
                </div>
              )}

              {searchedCenter && (
                <div className="mt-3 text-xs text-muted-foreground" data-testid="melomane-map-position-info">
                  Autour de : <strong className="text-white">{searchedCenter.name}</strong> · <span className="text-secondary font-medium">{shownVenues.length} établissement{shownVenues.length > 1 ? 's' : ''} à proximité</span>
                </div>
              )}
            </div>
            <div className="glassmorphism rounded-xl p-3 mb-6"><StyleFilterChips styles={allMapStyles} selected={mapStyles} onChange={setMapStyles} /></div>
            <ResetFiltersBtn testId="melomane-reset-filters"
              active={mapStyles.length > 0 || searchRadius !== 50 || !!searchedCenter || !!searchCity || !!venueQuery}
              onReset={() => { setMapStyles([]); setSearchRadius(50); setVenueQuery(''); forgetLastCity(); setSearchCity(''); setCityNotFound(false); setSearchedCenter(null); if (geoPosition) setMapCenter([geoPosition.latitude, geoPosition.longitude]); toast.success('Filtres réinitialisés'); }} />

            <div className="grid grid-cols-1 gap-8">
              <div className="h-[500px] rounded-2xl overflow-hidden neon-border relative z-0">
                <MapContainer center={mapCenter} zoom={geoPosition ? 12 : 6} className="h-full w-full" style={{ background: '#f2efe9' }} wheelPxPerZoomLevel={90}>
                  <JcTiles style={mapStyle} />
                  <MapController center={refPoint ? [refPoint.latitude, refPoint.longitude] : null} radiusKm={searchRadius} enabled={!venueQuery.trim()} />
                  <MapRef mapRef={mapRef} />
                  <FitAll venues={shownVenues} enabled={!refPoint || !!venueQuery.trim()} />
                  <ClickCloser onClose={() => setActiveVenue(null)} />
                  {searchedCenter && (
                    <Marker position={[searchedCenter.latitude, searchedCenter.longitude]} icon={L.divIcon({ className: '', html: '<div style="width:18px;height:18px;border-radius:50%;background:#d946ef;border:3px solid white;box-shadow:0 0 12px rgba(217,70,239,.8)"></div>', iconSize: [18, 18], iconAnchor: [9, 9] })}>
                      <Popup><p className="font-semibold">{searchedCenter.name}</p></Popup>
                    </Marker>
                  )}
                  {searchedCenter && showRadiusCircle && (
                    <Circle center={[searchedCenter.latitude, searchedCenter.longitude]} radius={searchRadius * 1000}
                      pathOptions={{ color: 'hsl(290 80% 60%)', fillColor: 'hsl(290 80% 60%)', fillOpacity: 0.1, weight: 2 }} />
                  )}
                  
                  {/* User position marker */}
                  {geoPosition && (
                    <>
                      <Marker 
                        position={[geoPosition.latitude, geoPosition.longitude]} 
                        icon={L.divIcon({
                          className: 'user-pulse-marker',
                          html: `
                            <div style="position: relative; display: flex; align-items: center; justify-content: center;">
                              <div style="width: 20px; height: 20px; background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%); border-radius: 50%; box-shadow: 0 0 20px rgba(34, 197, 94, 0.8); border: 3px solid white;"></div>
                            </div>
                          `,
                          iconSize: [20, 20],
                          iconAnchor: [10, 10],
                          popupAnchor: [0, -10]
                        })}
                      >
                        <Popup>
                          <div className="text-center">
                            <p className="font-semibold">📍 Ma position</p>
                            <p className="text-xs text-gray-500">Précision: ±{Math.round(geoPosition.accuracy)}m</p>
                          </div>
                        </Popup>
                      </Marker>
                      
                      {/* Search radius circle */}
                      {showRadiusCircle && !searchedCenter && (
                        <Circle
                          center={[geoPosition.latitude, geoPosition.longitude]}
                          radius={searchRadius * 1000}
                          pathOptions={{
                            color: 'hsl(290 80% 60%)',
                            fillColor: 'hsl(290 80% 60%)',
                            fillOpacity: 0.1,
                            weight: 2,
                            interactive: false
                          }}
                        />
                      )}
                    </>
                  )}
                  
                  {/* Venue markers with clustering */}
                    {spread.map((venue) => {
                      return (
                        <Marker 
                          key={venue.id} 
                          position={venue._pos} 
                          icon={venueIcon}
                          eventHandlers={{ click: () => { setActiveVenue(venue); zoomToVenue(mapRef, venue._pos); } }}
                        >
                          <AloneTooltip pos={venue._pos} all={spread}>
                            <div className="text-xs font-semibold">
                              {venue.name}
                            </div>
                          </AloneTooltip>
                          <Popup className="venue-popup">
                            <VenuePopupCard venue={venue} distanceKm={refPoint ? venue.distance_km : null} />
                          </Popup>
                        </Marker>
                      );
                    })}
                </MapContainer>
                <MapStyleToggle style={mapStyle} onChange={setMapStyle} />
                <PlacesCountBadge count={spread.length} />
                {activeVenue && <VenueBottomCard venue={activeVenue} onClose={() => setActiveVenue(null)} />}

                {/* Map controls overlay */}
                <div className="absolute bottom-4 right-4 flex flex-col gap-2 z-[1000]">
                  <Button
                    onClick={() => setShowRadiusCircle(!showRadiusCircle)}
                    variant="outline"
                    size="sm"
                    className={`rounded-full bg-background/80 backdrop-blur ${showRadiusCircle ? 'border-primary text-primary' : 'border-white/20'}`}
                  >
                    {showRadiusCircle ? 'Masquer zone' : 'Afficher zone'}
                  </Button>
                </div>
              </div>

              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="font-heading font-semibold text-xl">
                    {`${shownVenues.length} établissement${shownVenues.length > 1 ? 's' : ''} ${refPoint ? 'à proximité' : `répertorié${shownVenues.length > 1 ? 's' : ''}`}`}
                  </h2>
                  {refPoint && (
                    <span className="text-xs text-secondary">
                      Dans un rayon de {searchRadius}km
                    </span>
                  )}
                </div>
                {loading ? (
                  <div className="flex items-center justify-center h-64">
                    <Loader2 className="w-8 h-8 animate-spin text-primary" />
                  </div>
                ) : (
                  <div className="space-y-3 max-h-[420px] overflow-y-auto pr-2">
                    {shownVenues.map((venue) => (
                      <Link key={venue.id} to={`/venue/${venue.id}`} data-testid={`melomane-venue-item-${venue.id}`}>
                        <div className="card-venue p-4 hover:border-primary/50 transition-all cursor-pointer flex items-center gap-3">
                          {venue.profile_image ? <img src={venue.profile_image} alt={venue.name} className="w-12 h-12 rounded-xl object-cover flex-shrink-0" />
                            : <div className="w-12 h-12 rounded-xl bg-primary/20 flex items-center justify-center flex-shrink-0"><Music className="w-5 h-5 text-primary" /></div>}
                          <div className="min-w-0">
                            <h3 className="font-heading font-semibold">{venue.name}</h3>
                            <p className="text-sm text-muted-foreground flex items-center gap-1"><MapPin className="w-3 h-3" />{venue.city}</p>
                            {venue.music_styles?.length > 0 && <p className="text-xs text-muted-foreground truncate">{venue.music_styles.slice(0, 3).join(" · ")}</p>}
                            {venue.distance_km != null && <p className="text-xs text-primary">📍 {fmtKm(venue.distance_km)}</p>}
                          </div>
                        </div>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            </div>
            </>)}
          </TabsContent>

          {/* Participations Tab */}
          <TabsContent value="participations">
            <div className="glassmorphism rounded-2xl p-6">
              <h2 className="font-heading font-semibold text-xl mb-4">Mes Participations</h2>
              {participations.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground">
                  <CalendarIcon className="w-12 h-12 mx-auto mb-4 opacity-50" />
                  <p>Vous n'avez pas encore marqué de participation</p>
                  <p className="text-sm mt-2">Consultez la carte pour découvrir les événements</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {participations.map((participation) => (
                    <div key={participation.id} className="card-venue p-5">
                      <div className="flex items-start justify-between mb-3">
                        <div className="flex-1">
                          <p className="font-heading font-semibold text-lg mb-1">
                            {participation.event_type === 'jam' ? '🎸 Bœuf musical' :
                             participation.event_type === 'concert' ? '🎤 Concert' :
                             participation.event_type === 'karaoke' ? '🎤 Karaoké' :
                             participation.event_type === 'spectacle' ? '🎭 Spectacle' : 'Événement'}
                          </p>
                          {participation.event_title && (
                            <p className="text-sm font-medium text-foreground/90 mb-1">{participation.event_title}</p>
                          )}
                          <p className="text-sm text-muted-foreground flex items-center gap-1">
                            <MapPin className="w-3 h-3" />
                            {participation.venue_name || 'Établissement inconnu'}
                            {participation.venue_city && ` • ${participation.venue_city}`}
                          </p>
                          {participation.event_date && (
                            <p className="text-xs text-muted-foreground mt-1">
                              📅 {new Date(participation.event_date).toLocaleDateString('fr-FR', { 
                                weekday: 'long', 
                                day: 'numeric', 
                                month: 'long' 
                              })}
                              {participation.event_time && ` à ${participation.event_time}`}
                            </p>
                          )}
                        </div>
                        <span className="px-3 py-1 bg-green-500/20 text-green-400 rounded-full text-xs flex items-center gap-1 ml-2">
                          <Check className="w-3 h-3" />
                          Participant
                        </span>
                      </div>
                      <div className="flex items-center justify-between mt-3 pt-3 border-t border-border">
                        <p className="text-xs text-muted-foreground">
                          Ajouté le {new Date(participation.created_at).toLocaleDateString('fr-FR')}
                        </p>
                        {participation.event_date && (
                          <Button
                            size="sm"
                            variant="outline"
                            className="h-8 text-xs"
                            onClick={() => {
                              // Create calendar event
                              const event = {
                                title: participation.event_title || 
                                       (participation.event_type === 'jam' ? 'Bœuf musical' :
                                        participation.event_type === 'concert' ? 'Concert' :
                                        participation.event_type === 'karaoke' ? 'Karaoké' :
                                        participation.event_type === 'spectacle' ? 'Spectacle' : 'Événement'),
                                location: `${participation.venue_name || 'Établissement'}${participation.venue_city ? ', ' + participation.venue_city : ''}`,
                                startDate: new Date(`${participation.event_date}T${participation.event_time || '20:00'}`),
                                endDate: new Date(`${participation.event_date}T${participation.event_time || '20:00'}`),
                              };
                              
                              // Add 2 hours to end date
                              event.endDate.setHours(event.endDate.getHours() + 2);
                              
                              // Format dates for ICS
                              const formatDate = (date) => {
                                return date.toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
                              };
                              
                              // Create ICS file content
                              const icsContent = [
                                'BEGIN:VCALENDAR',
                                'VERSION:2.0',
                                'PRODID:-//Jam Connexion//FR',
                                'BEGIN:VEVENT',
                                `UID:${participation.id}@jamconnexion.com`,
                                `DTSTAMP:${formatDate(new Date())}`,
                                `DTSTART:${formatDate(event.startDate)}`,
                                `DTEND:${formatDate(event.endDate)}`,
                                `SUMMARY:${event.title}`,
                                `LOCATION:${event.location}`,
                                `DESCRIPTION:Événement musical - ${event.title}`,
                                'END:VEVENT',
                                'END:VCALENDAR'
                              ].join('\r\n');
                              
                              // Create and download ICS file
                              const blob = new Blob([icsContent], { type: 'text/calendar;charset=utf-8' });
                              const link = document.createElement('a');
                              link.href = URL.createObjectURL(blob);
                              link.download = `event-${participation.id}.ics`;
                              document.body.appendChild(link);
                              link.click();
                              document.body.removeChild(link);
                              URL.revokeObjectURL(link.href);
                              
                              toast.success('Événement téléchargé ! Ouvrez le fichier pour l\'ajouter à votre calendrier.');
                            }}
                          >
                            <CalendarIcon className="w-3 h-3 mr-1" />
                            Ajouter au calendrier
                          </Button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </TabsContent>

          {/* Établissements Tab */}
          {/* Établissements Tab */}
          <TabsContent value="etablissements">
            <VenuesTab
              venues={venues}
              subscriptions={subscriptions}
              onSubscribe={handleSubscribe}
              onUnsubscribe={handleUnsubscribe}
            />
          </TabsContent>

          {/* Connexions Tab */}
          <TabsContent value="connexions">
            <div className="glassmorphism rounded-2xl p-6">
              <h2 className="font-heading font-semibold text-2xl mb-6">Mes Connexions</h2>
              {subscriptions.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground">
                  <Heart className="w-12 h-12 mx-auto mb-4 opacity-50" />
                  <p>Vous n'êtes connecté à aucun établissement</p>
                  <p className="text-sm mt-2">Visitez les profils d'établissements et connectez-vous pour suivre leurs événements</p>
                  <Button 
                    onClick={() => setActiveTab("etablissements")} 
                    className="mt-4 bg-primary hover:bg-primary/90 rounded-full"
                  >
                    Découvrir les établissements
                  </Button>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {subscriptions.map((sub) => (
                    <Link 
                      key={sub.venue_id} 
                      to={`/venue/${sub.venue_id}`}
                      className="card-venue p-5 cursor-pointer hover:scale-105 transition-transform block"
                    >
                      <div className="flex items-center gap-4">
                        {sub.venue_image ? (
                          <LazyImage 
                            src={sub.venue_image} 
                            alt={sub.venue_name} 
                            className="w-14 h-14 rounded-xl object-cover" 
                          />
                        ) : (
                          <div className="w-14 h-14 rounded-xl bg-primary/20 flex items-center justify-center">
                            <Music className="w-7 h-7 text-primary" />
                          </div>
                        )}
                        <div>
                          <h3 className="font-heading font-semibold">{sub.venue_name}</h3>
                          <p className="text-sm text-muted-foreground">{sub.city}</p>
                        </div>
                      </div>
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </TabsContent>

          {/* Settings Tab */}
          <TabsContent value="settings">
            <div className="glassmorphism rounded-2xl p-6">
              <h2 className="font-heading font-semibold text-xl mb-6">Paramètres</h2>
              <div className="space-y-6">
                <NearbyAlertSettings />
                <NotificationPreferences token={token} role="melomane" />
                <OnlineStatusSelector />
                <BackgroundSyncSettings />
                <AdConsentPreferences />
              </div>
            </div>
          </TabsContent>

        </Tabs>
      </main>

      {/* Build 95.2 — Banner publicitaire persistante mélomanes free (post-consent RGPD) */}
      {shouldShowAd && <AdBanner position="sticky-bottom" testId="ad-banner-melomane" />}
    </div>
  );
}
