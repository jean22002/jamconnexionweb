import { cateringLabel, attendanceLabel, paymentLabel } from "../utils/catering";
import { sortByTag, tagLabel, tagOf } from "../data/galleryTags";
import { NavigationButtons } from '../components/NavigationButtons';
import { OrganizerPublicEvents } from '../components/OrganizerPublicEvents';
import { isOrganizerType } from '../data/organizers';
import { useState, useEffect, useCallback, useMemo } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import axios from "axios";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Textarea } from "../components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../components/ui/tabs";
import { 
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger
} from "../components/ui/dialog";
import { 
  Music, MapPin, Globe, Instagram, Facebook, Phone, ArrowLeft, Loader2, 
  Check, Clock, Guitar, Bell, BellOff, CalendarIcon, Send, Users, User, AlertCircle, Heart, Navigation, Flag, X
} from "lucide-react";
import LazyImage from "../components/LazyImage";
import { useAuth } from "../context/AuthContext";
import { useBadgeAutoCheck } from "../hooks/useBadgeAutoCheck";
import { toast } from "sonner";
import JoinEventButton from "../components/JoinEventButton";
import { StarRating, StarRatingInput } from "../components/StarRating";
import Calendar from "../components/Calendar";
import UserBadges from "../components/UserBadges";
import ReportProfileDialog from "../components/ReportProfileDialog";
import { buildImageUrl } from "../utils/urlBuilder";
import { sortEventsUpcomingFirst, isEventPast, pastEventCardClass } from "../utils/eventUtils";
import { detectFormationType, formationLabel, checkSlotCompat } from "../utils/formationCompatibility";
import AdInterstitial from "../components/AdInterstitial";
import { useAdConsent } from "../hooks/useAdConsent";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function VenueDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, token } = useAuth();
  const { triggerBadgeCheck } = useBadgeAutoCheck();
  const [venue, setVenue] = useState(null);
  const [loading, setLoading] = useState(true);
  const [jams, setJams] = useState([]);
  const [concerts, setConcerts] = useState([]);
  const [karaokes, setKaraokes] = useState([]);
  const [spectacles, setSpectacles] = useState([]);
  const [planningSlots, setPlanningSlots] = useState([]);
  const [myApplications, setMyApplications] = useState([]);
  // Build 152.8 — Modal d'annulation de candidature (utilise flow validation Build 152.6)
  const [cancelDialogApp, setCancelDialogApp] = useState(null);
  const [cancelReason, setCancelReason] = useState("");
  const [cancelling, setCancelling] = useState(false);

  // Build 152.7 — filtres dérivés pour la tab Candidatures (musicien sur profil bar)
  const openSlots = useMemo(() => {
    const todayISO = new Date().toISOString().slice(0, 10);
    const appliedIds = new Set(myApplications.map(a => a.planning_slot_id));
    return planningSlots
      .filter(s => s.type === 'application' || !s.type) // 'application' explicit, ou legacy sans type
      .filter(s => s.is_open !== false)
      .filter(s => s.date && s.date >= todayISO)
      .filter(s => !appliedIds.has(s.id))
      .sort((a, b) => (a.date || '').localeCompare(b.date || ''));
  }, [planningSlots, myApplications]);

  const myApplicationsSorted = useMemo(() => {
    // Tri : date du slot croissante, puis created_at desc
    return [...myApplications].sort((a, b) => {
      const cmp = (a.slot_date || '').localeCompare(b.slot_date || '');
      if (cmp !== 0) return cmp;
      return (b.created_at || '').localeCompare(a.created_at || '');
    });
  }, [myApplications]);
  const [showApplyDialog, setShowApplyDialog] = useState(false);
  const [selectedSlot, setSelectedSlot] = useState(null);
  // Build 95.2 — PRO check musicien + consentement RGPD pour interstitiel pub
  const [musicianIsPro, setMusicianIsPro] = useState(false);
  const [showAdInterstitial, setShowAdInterstitial] = useState(false);
  const { canShowAds } = useAdConsent(token);
  const [applicationForm, setApplicationForm] = useState({
    band_name: "", band_photo: "", description: "", music_style: "",
    links: { facebook: "", instagram: "", youtube: "" },
    contact_email: "", contact_phone: ""
  });
  const [musicianProfile, setMusicianProfile] = useState(null);
  const [selectedBandOrSolo, setSelectedBandOrSolo] = useState("");
  const [activeEvents, setActiveEvents] = useState([]);
  const [currentParticipation, setCurrentParticipation] = useState(null);
  const [myParticipations, setMyParticipations] = useState([]);
  const [loadingParticipations, setLoadingParticipations] = useState(true); // Track if participations are still loading
  const [reviews, setReviews] = useState([]);
  const [averageRating, setAverageRating] = useState(0);
  const [totalReviews, setTotalReviews] = useState(0);
  const [showReviewDialog, setShowReviewDialog] = useState(false);
  const [reviewForm, setReviewForm] = useState({ rating: 5, comment: "" });
  const [submittingReview, setSubmittingReview] = useState(false);
  const [bandsPlayed, setBandsPlayed] = useState([]);
  const [loadingBands, setLoadingBands] = useState(false);
  const [isSubscribed, setIsSubscribed] = useState(false);
  const [subscribing, setSubscribing] = useState(false);
  const [currentMonth, setCurrentMonth] = useState(new Date());
  const [selectedDate, setSelectedDate] = useState(null);
  const [showReportDialog, setShowReportDialog] = useState(false);
  const [showCalendarView, setShowCalendarView] = useState(false);
  const [selectedSlotForPreview, setSelectedSlotForPreview] = useState(null);

  // Helper function to add event to calendar
  const addToCalendar = (eventData) => {
    const { id: eventId, title, date, start_time, end_time, type, location } = eventData;
    
    const eventTitle = title || 
                       (type === 'jam' ? 'Bœuf musical' :
                        type === 'concert' ? 'Concert' :
                        type === 'karaoke' ? 'Karaoké' :
                        type === 'spectacle' ? 'Spectacle' : 'Événement');
    
    const startDate = new Date(`${date}T${start_time || '20:00'}`);
    const endDate = new Date(`${date}T${end_time || start_time || '22:00'}`);
    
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
      `UID:${eventId}@jamconnexion.com`,
      `DTSTAMP:${formatDate(new Date())}`,
      `DTSTART:${formatDate(startDate)}`,
      `DTEND:${formatDate(endDate)}`,
      `SUMMARY:${eventTitle}`,
      `LOCATION:${location || (venue ? `${venue.name}, ${venue.city || ''}` : '')}`,
      `DESCRIPTION:${eventTitle} - ${venue?.name || 'Jam Connexion'}`,
      'END:VEVENT',
      'END:VCALENDAR'
    ].join('\r\n');
    
    // Create and download ICS file
    const blob = new Blob([icsContent], { type: 'text/calendar;charset=utf-8' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = `event-${eventId}.ics`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(link.href);
    
    toast.success('Événement téléchargé ! Ouvrez le fichier pour l\'ajouter à votre calendrier.');
  };

  const fetchVenue = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/venues/${id}`);
      
      // Transform image URLs using buildImageUrl
      const venueData = {
        ...response.data,
        profile_image: buildImageUrl(response.data.profile_image),
        cover_image: buildImageUrl(response.data.cover_image)
      };
      
      setVenue(venueData);
    } catch (error) {
      console.error("Error fetching venue:", error);
      setVenue(null); // Explicitly set to null on error
    } finally {
      setLoading(false);
    }
  }, [id]);

  const fetchEvents = useCallback(async () => {
    try {
      const [jamsRes, concertsRes, karaokeRes, spectacleRes, planningRes] = await Promise.all([
        axios.get(`${API}/venues/${id}/jams`),
        axios.get(`${API}/venues/${id}/concerts`),
        axios.get(`${API}/venues/${id}/karaoke`),
        axios.get(`${API}/venues/${id}/spectacle`),
        axios.get(`${API}/venues/${id}/planning`)
      ]);
      setJams(Array.isArray(jamsRes.data) ? jamsRes.data : []);
      setConcerts(Array.isArray(concertsRes.data) ? concertsRes.data : []);
      setKaraokes(Array.isArray(karaokeRes.data) ? karaokeRes.data : []);
      setSpectacles(Array.isArray(spectacleRes.data) ? spectacleRes.data : []);
      setPlanningSlots(Array.isArray(planningRes.data) ? planningRes.data : []);
    } catch (error) {
      console.error("Error fetching events:", error);
      // Ensure arrays stay as empty arrays even on error
      setJams([]);
      setConcerts([]);
      setKaraokes([]);
      setSpectacles([]);
      setPlanningSlots([]);
    }
  }, [id]);

  const checkSubscription = useCallback(async () => {
    if (!token || !user || (user.role !== "musician" && user.role !== "melomane")) return;
    try {
      const response = await axios.get(`${API}/venues/${id}/subscription-status`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setIsSubscribed(response.data.subscribed);
    } catch (error) {
      console.error("Error:", error);
    }
  }, [id, token, user]);

  // Build 95.2 — récupère le statut PRO du musicien connecté pour gating pub
  const fetchMusicianPro = useCallback(async () => {
    if (!token || !user || user.role !== "musician") {
      setMusicianIsPro(false);
      return;
    }
    try {
      const res = await axios.get(`${API}/musicians/me/subscription-status`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const tier = res.data?.tier;
      const status = res.data?.status;
      const inTrial = res.data?.in_trial === true;
      setMusicianIsPro(tier === "pro" && (status === "active" || inTrial));
    } catch {
      setMusicianIsPro(false);
    }
  }, [token, user]);

  const fetchActiveEvents = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/venues/${id}/active-events`);
      setActiveEvents(Array.isArray(response.data) ? response.data : []);
    } catch (error) {
      console.error("Error fetching active events:", error);
      setActiveEvents([]);
    }
  }, [id]);

  const fetchReviews = useCallback(async () => {
    try {
      // Build 152.25 — endpoints backend réels (routes/reviews.py)
      const [reviewsRes, statsRes] = await Promise.all([
        axios.get(`${API}/reviews/venue/${id}`),
        axios.get(`${API}/reviews/venue/${id}/stats`)
      ]);
      setReviews(Array.isArray(reviewsRes.data) ? reviewsRes.data : []);
      setAverageRating(statsRes.data.average_overall || 0);
      setTotalReviews(statsRes.data.total_reviews || 0);
    } catch (error) {
      console.error("Error fetching reviews:", error);
      setReviews([]);
      setAverageRating(0);
      setTotalReviews(0);
    }
  }, [id]);


  const fetchMyApplications = useCallback(async () => {
    if (!token || !user || user.role !== "musician") return;
    try {
      const response = await axios.get(`${API}/applications/my`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      // Build 152.7 — filter by slot_venue_name (venue_id absent from response payload)
      const allApps = Array.isArray(response.data) ? response.data : [];
      const venueApplications = venue?.name
        ? allApps.filter(app => app.slot_venue_name === venue.name)
        : allApps;
      setMyApplications(venueApplications);
    } catch (error) {
      console.error("Error fetching applications:", error);
      setMyApplications([]);
    }
  }, [token, user, venue?.name]);

  // Build 152.8 — Handler d'annulation de candidature (pending → suppression, accepted → demande validation)
  const handleCancelMyApplication = async () => {
    if (!cancelDialogApp || !token) return;
    setCancelling(true);
    try {
      const res = await axios.post(
        `${API}/applications/${cancelDialogApp.id}/cancel`,
        { reason: cancelReason.slice(0, 500) },
        { headers: { Authorization: `Bearer ${token}` } }
      );
      const action = res?.data?.action;
      if (action === "deleted") {
        toast.success("Candidature annulée.");
      } else if (action === "cancellation_requested") {
        toast.success("Demande d'annulation envoyée à l'établissement.");
      } else {
        toast.success("Annulation prise en compte.");
      }
      setCancelDialogApp(null);
      setCancelReason("");
      await fetchMyApplications();
    } catch (err) {
      const detail = err?.response?.data?.detail || "Impossible d'annuler cette candidature.";
      toast.error(detail);
    } finally {
      setCancelling(false);
    }
  };


  const handleSubscribe = async () => {
    if (!token || !user || (user.role !== "musician" && user.role !== "melomane")) {
      toast.error("Connectez-vous pour vous connecter à cet établissement");
      return;
    }

    setSubscribing(true);
    try {
      if (isSubscribed) {
        // Unsubscribe
        await axios.delete(
          `${API}/venues/${id}/unsubscribe`,
          { headers: { Authorization: `Bearer ${token}` } }
        );
        setIsSubscribed(false);
        toast.success("Déconnecté de cet établissement");
      } else {
        // Subscribe
        await axios.post(
          `${API}/venues/${id}/subscribe`,
          {},
          { headers: { Authorization: `Bearer ${token}` } }
        );
        setIsSubscribed(true);
        toast.success("Connecté à cet établissement ! Il apparaîtra dans votre onglet Connexions.");
        
        // ⭐ Check for new badges after subscribing
        triggerBadgeCheck();
      }
      fetchVenue(); // Refresh subscriber count
    } catch (error) {
      console.error("Error:", error);
      const action = isSubscribed ? "déconnexion" : "connexion";
      toast.error(`Erreur lors de la ${action}`);
    } finally {
      setSubscribing(false);
    }
  };

  const fetchBandsPlayed = useCallback(async () => {
    setLoadingBands(true);
    try {
      const response = await axios.get(`${API}/venues/${id}/bands-played`);
      setBandsPlayed(Array.isArray(response.data) ? response.data : []);
    } catch (error) {
      console.error("Error fetching bands:", error);
      setBandsPlayed([]);
    } finally {
      setLoadingBands(false);
    }
  }, [id]);

  const fetchCurrentParticipation = useCallback(async () => {
    if (!token || !user || (user.role !== "musician" && user.role !== "melomane")) {
      setLoadingParticipations(false);
      return;
    }
    setLoadingParticipations(true);
    try {
      if (user.role === "musician") {
        // Fetch current live participation (for jams)
        const currentRes = await axios.get(`${API}/musicians/me/current-participation`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        setCurrentParticipation(currentRes.data);
        
        // Fetch all active participations (for concerts)
        const allRes = await axios.get(`${API}/musicians/me/participations`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        setMyParticipations(allRes.data || []);
      } else if (user.role === "melomane") {
        // For melomanes, fetch participations from melomane API
        const allRes = await axios.get(`${API}/melomanes/me/participations`, {
          headers: { Authorization: `Bearer ${token}` }
        });
        setMyParticipations(allRes.data || []);
        // Check if currently participating in any ACTIVE event at this venue
        // IMPORTANT: Only consider participations where active=true
        const activeParticipations = (allRes.data || []).filter(p => p.active !== false);
        const currentForVenue = activeParticipations.find(p => p.venue_id === id);
        setCurrentParticipation(currentForVenue || null);
      }
    } catch (error) {
      console.error("Error fetching participation:", error);
    } finally {
      setLoadingParticipations(false);
    }
  }, [token, user, id]);

  useEffect(() => {
    fetchVenue();
    fetchEvents();
    fetchActiveEvents();
    fetchReviews();
    fetchBandsPlayed();
    checkSubscription();
  }, [fetchVenue, fetchEvents, fetchActiveEvents, fetchReviews, fetchBandsPlayed, checkSubscription]);

  useEffect(() => {
    checkSubscription();
    fetchCurrentParticipation();
    fetchMyApplications();
    fetchMusicianPro();
  }, [checkSubscription, fetchCurrentParticipation, fetchMyApplications, fetchMusicianPro]);

  // Auto-refresh events and venue info every 10 seconds to update in real-time
  useEffect(() => {
    const interval = setInterval(() => {
      fetchEvents(); // Refresh events to get updated participant counts
      fetchActiveEvents(); // Refresh active events
      fetchVenue(); // Refresh venue profile info (subscribers count, etc.)
    }, 10000); // 10 secondes pour un rafraîchissement plus rapide

    return () => clearInterval(interval);
  }, [fetchEvents, fetchActiveEvents, fetchVenue]);

  const submitApplication = async () => {
    if (!selectedSlot) return;
    try {
      await axios.post(`${API}/applications`, {
        planning_slot_id: selectedSlot.id,
        ...applicationForm
      }, { headers: { Authorization: `Bearer ${token}` } });
      toast.success("Candidature envoyée!");
      setShowApplyDialog(false);
      setApplicationForm({ band_name: "", band_photo: "", description: "", music_style: "", links: { facebook: "", instagram: "", youtube: "" }, contact_email: "", contact_phone: "" });
      fetchMyApplications(); // Refresh applications to update calendar
    } catch (error) {
      const d = error.response?.data?.detail;
      toast.error(typeof d === "string" ? d : d?.message || "Erreur");
    }
  };

  const openApplyDialog = (slot) => {
    if (!token) {
      toast.error("Connectez-vous pour postuler");
      return;
    }
    if (user?.role !== "musician") {
      toast.error("Seuls les musiciens peuvent postuler");
      return;
    }
    setSelectedSlot(slot);
    // Build 95.2 — interstitiel pub 5s pour les musiciens free avec consentement RGPD
    if (!musicianIsPro && canShowAds) {
      setShowAdInterstitial(true);
    } else {
      setShowApplyDialog(true);
    }
    // Load musician profile to get bands
    if (!musicianProfile && token) {
      fetchMusicianProfile();
    }
  };

  const fetchMusicianProfile = async () => {
    try {
      const response = await axios.get(`${API}/musicians/me`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      setMusicianProfile(response.data);
    } catch (error) {
      console.error("Error fetching musician profile:", error);
    }
  };

  const handleBandSelection = (value) => {
    setSelectedBandOrSolo(value);
    
    if (value === "solo") {
      // Fill form with solo profile data
      const soloProfile = musicianProfile?.solo_profile || {};
      setApplicationForm({
        band_name: `${musicianProfile?.pseudo || "Artiste solo"}`,
        band_photo: musicianProfile?.profile_image || "",
        description: soloProfile.bio || musicianProfile?.bio || "",
        music_style: soloProfile.music_styles?.join(", ") || musicianProfile?.music_styles?.join(", ") || "",
        links: {
          facebook: soloProfile.facebook || musicianProfile?.facebook || "",
          instagram: soloProfile.instagram || musicianProfile?.instagram || "",
          youtube: soloProfile.youtube || musicianProfile?.youtube || "",
          website: soloProfile.website || musicianProfile?.website || "",
          bandcamp: soloProfile.bandcamp || musicianProfile?.bandcamp || ""
        },
        contact_email: "", // Build 302 — coordonnées privées par défaut (contact via la messagerie)
        contact_phone: ""
      });
    } else {
      // Find selected band and fill form with band data
      const selectedBand = musicianProfile?.bands?.find(b => b.name === value);
      if (selectedBand) {
        setApplicationForm({
          band_name: selectedBand.name,
          band_photo: selectedBand.photo || "",
          description: selectedBand.bio || "",
          music_style: selectedBand.music_styles?.join(", ") || "",
          links: {
            facebook: selectedBand.facebook || "",
            instagram: selectedBand.instagram || "",
            youtube: selectedBand.youtube || "",
            website: selectedBand.website || "",
            bandcamp: selectedBand.bandcamp || ""
          },
          contact_email: "", // Build 302 — coordonnées privées par défaut (contact via la messagerie)
          contact_phone: ""
        });
      }
    }
  };

  const handleParticipationChange = async (isJoining = true, eventId = null, eventType = null) => {
    console.log(`🔄 handleParticipationChange appelé (${isJoining ? 'JOIN' : 'LEAVE'}, event: ${eventId})`);
    
    // Update counters optimistically IMMEDIATELY
    if (eventType === 'jam' || !eventType) {
      if (isJoining) {
        setJams(prevJams => prevJams.map(j => 
          j.id === eventId ? {...j, participants_count: (j.participants_count || 0) + 1} : j
        ));
      } else {
        setJams(prevJams => prevJams.map(j => 
          j.id === eventId ? {...j, participants_count: Math.max(0, (j.participants_count || 0) - 1)} : j
        ));
      }
    }
    
    if (eventType === 'concert' || !eventType) {
      if (isJoining) {
        setConcerts(prevConcerts => prevConcerts.map(c => 
          c.id === eventId ? {...c, participants_count: (c.participants_count || 0) + 1} : c
        ));
      } else {
        setConcerts(prevConcerts => prevConcerts.map(c => 
          c.id === eventId ? {...c, participants_count: Math.max(0, (c.participants_count || 0) - 1)} : c
        ));
      }
    }
    
    // Update participation status for the button state
    await fetchCurrentParticipation();
    
    // DON'T fetch events immediately - let the optimistic update stay
    // The user can manually refresh if they want to see the backend confirmed value
    console.log('✅ Mise à jour optimiste appliquée');
  };

  const submitReview = async () => {
    if (!token) {
      toast.error("Connectez-vous pour laisser un avis");
      return;
    }

    setSubmittingReview(true);
    try {
      await axios.post(`${API}/reviews`, {
        venue_id: id,
        rating: reviewForm.rating,
        comment: reviewForm.comment
      }, { headers: { Authorization: `Bearer ${token}` } });
      
      toast.success("Avis publié ! Merci pour votre retour 🎵");
      setShowReviewDialog(false);
      setReviewForm({ rating: 5, comment: "" });
      fetchReviews();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Erreur lors de la publication de l'avis");
    } finally {
      setSubmittingReview(false);
    }
  };

  const reportReview = async (reviewId) => {
    if (!token) {
      toast.error("Connectez-vous pour signaler un avis");
      return;
    }

    try {
      await axios.post(`${API}/reviews/${reviewId}/report`, {}, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success("Avis signalé");
      fetchReviews();
    } catch (error) {
      toast.error("Erreur lors du signalement");
    }
  };

  const deleteReview = async (reviewId) => {
    if (!token) {
      toast.error("Connectez-vous pour supprimer un avis");
      return;
    }

    const confirmDelete = window.confirm("Êtes-vous sûr de vouloir supprimer cet avis ?");
    if (!confirmDelete) return;

    try {
      await axios.delete(`${API}/reviews/${reviewId}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      toast.success("Avis supprimé avec succès");
      fetchReviews();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Erreur lors de la suppression");
    }
  };

  if (loading) {
    return <div className="min-h-screen bg-background flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary" /></div>;
  }

  if (!venue) {
    return (
      <div className="min-h-screen bg-background flex flex-col items-center justify-center gap-4">
        <Music className="w-16 h-16 text-muted-foreground" />
        <p className="text-muted-foreground">Établissement non trouvé</p>
        <Link to="/"><Button className="bg-primary hover:bg-primary/90 rounded-full">Retour</Button></Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background" data-testid="venue-detail">
      {/* Header */}
      <header className="sticky top-0 z-50 glassmorphism">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <Link to="/" className="flex items-center gap-2">
              <img src="/logo-jamconnexion.png" alt="Jam Connexion" className="w-10 h-10 rounded-full object-cover shrink-0 shadow-[0_0_12px_rgba(168,85,247,0.45)]" data-testid="brand-logo" />
              <span className="font-heading font-bold text-xl text-gradient">Jam Connexion</span>
            </Link>
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Link 
          to={user?.role === "musician" ? "/musician" : user?.role === "melomane" ? "/melomane" : "/"} 
          className="inline-flex items-center gap-2 text-muted-foreground hover:text-white transition-colors mb-6"
        >
          <ArrowLeft className="w-4 h-4" /> Retour
        </Link>

        {/* Expired Subscription Warning */}
        {venue?.subscription_status === "expired" && (
          <div className="glassmorphism border-2 border-orange-500/50 rounded-2xl p-6 mb-6">
            <div className="flex items-start gap-4">
              <div className="w-12 h-12 rounded-full bg-orange-500/20 flex items-center justify-center flex-shrink-0">
                <AlertCircle className="w-6 h-6 text-orange-400" />
              </div>
              <div>
                <h3 className="font-heading font-semibold text-lg mb-2">
                  Établissement temporairement non disponible
                </h3>
                <p className="text-muted-foreground">
                  L&apos;établissement n&apos;est plus abonné à Jam Connexion pour le moment. 
                  Vous ne pouvez pas candidater ou participer aux événements actuellement.
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Hero */}
        <div className="relative rounded-3xl overflow-hidden mb-8">
          <div className="h-64 md:h-80" style={{
            backgroundImage: venue.cover_image ? `url(${venue.cover_image})` : `url(https://images.pexels.com/photos/3784221/pexels-photo-3784221.jpeg)`,
            backgroundSize: 'cover', backgroundPosition: 'center'
          }}>
            <div className="absolute inset-0 bg-gradient-to-t from-background via-background/50 to-transparent"></div>
          </div>
          
          <div className="absolute bottom-0 left-0 right-0 p-6 md:p-8">
            <div className="flex flex-wrap items-center gap-3 mb-3">
              {venue.subscription_status === "active" && (
                <span className="px-3 py-1 bg-green-500/20 text-green-400 text-xs rounded-full flex items-center gap-1">
                  <Check className="w-3 h-3" /> Vérifié
                </span>
              )}
              {venue.has_stage && <span className="px-3 py-1 bg-primary/20 text-primary text-xs rounded-full">Scène</span>}
              {venue.has_sound_engineer && <span className="px-3 py-1 bg-secondary/20 text-secondary text-xs rounded-full">Ingé son</span>}
              {venue.has_pa_system && <span className="px-3 py-1 bg-blue-500/20 text-blue-400 text-xs rounded-full">Sono</span>}
            </div>
            
            <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-4">
              <div className="flex-1 min-w-0">
                {isOrganizerType(venue.venue_type) && (
                  <span className="inline-block mb-2 px-3 py-1 rounded-full text-xs bg-fuchsia-500/20 text-fuchsia-200" data-testid="venue-category-badge">{venue.venue_type}</span>
                )}
                <h1 className="font-heading font-bold text-3xl md:text-4xl mb-2 truncate">{venue.name}</h1>
                <div className="flex flex-col gap-2">
                  <div className="flex items-center gap-2 text-muted-foreground text-sm">
                    <MapPin className="w-4 h-4 flex-shrink-0" />
                    <span className="truncate">{[venue.address, [venue.postal_code, venue.city].filter(Boolean).join(" ")].filter(Boolean).join(", ")}</span>
                  </div>
                  
                  {/* Itinéraire GPS : Google Maps / Waze (pas d'itinéraire vers une adresse administrative masquée) */}
                  {venue.latitude ? <NavigationButtons
                    latitude={venue.latitude}
                    longitude={venue.longitude}
                    address={[venue.address, venue.postal_code, venue.city].filter(Boolean).join(" ")}
                  /> : null}
                </div>
              </div>
              
              <div className="flex flex-col gap-2 w-full md:w-auto">
                {(user?.role === "musician" || user?.role === "melomane") && (
                  <Button 
                    onClick={handleSubscribe} 
                    disabled={subscribing}
                    size="lg"
                    className={`
                      rounded-full px-6 py-3 gap-2 font-bold transition-all transform hover:scale-105 shadow-lg
                      ${isSubscribed 
                        ? 'bg-muted hover:bg-muted/80 text-foreground border-2 border-white/20' 
                        : 'bg-gradient-to-r from-green-500 to-emerald-600 hover:from-green-600 hover:to-emerald-700 text-white shadow-green-500/50'
                      }
                    `}
                    data-testid="subscribe-btn"
                  >
                    {subscribing ? (
                      <><Loader2 className="w-4 h-4 animate-spin" /> Chargement...</>
                    ) : isSubscribed ? (
                      <><Check className="w-4 h-4" /> Connecté</>
                    ) : (
                      <><Heart className="w-4 h-4 fill-current" /> Se connecter</>
                    )}
                  </Button>
                )}
                
                {user && user.id !== venue?.user_id && token && (
                  <Button
                    variant="outline"
                    onClick={() => setShowReportDialog(true)}
                    className="rounded-full border-red-500/50 text-red-500 hover:bg-red-500/10 gap-2"
                  >
                    <Flag className="w-4 h-4" />
                    Signaler
                  </Button>
                )}
              </div>
            </div>
            
            <div className="flex items-center gap-2 mt-2 text-muted-foreground">
              <Users className="w-4 h-4" />
              <span>{venue.subscribers_count} abonnés</span>
            </div>
          </div>
        </div>

        {/* Tabs */}
        <Tabs defaultValue="info" className="w-full">
          <TabsList className="flex w-full overflow-x-auto bg-muted/50 rounded-full p-1 mb-6 gap-1 scrollbar-thin scrollbar-thumb-primary/50 scrollbar-track-transparent">
            <TabsTrigger value="info" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">Profil</TabsTrigger>
            <TabsTrigger value="jams" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">Bœufs ({jams?.length || 0})</TabsTrigger>
            <TabsTrigger value="concerts" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">Concerts ({concerts?.length || 0})</TabsTrigger>
            <TabsTrigger value="karaoke" className="rounded-full whitespace-nowrap flex-shrink-0 px-4" data-testid="venue-tab-karaoke">Karaoké ({karaokes?.length || 0})</TabsTrigger>
            <TabsTrigger value="spectacle" className="rounded-full whitespace-nowrap flex-shrink-0 px-4" data-testid="venue-tab-spectacle">Spectacle ({spectacles?.length || 0})</TabsTrigger>
            {/* Build 281 — Candidatures visibles par tous (seuls les musiciens peuvent postuler) */}
            <TabsTrigger value="planning" className="rounded-full whitespace-nowrap flex-shrink-0 px-4" data-testid="venue-tab-candidatures">Candidatures ({openSlots?.length || 0}{myApplicationsSorted.length > 0 ? ` + ${myApplicationsSorted.length}` : ''})</TabsTrigger>
            <TabsTrigger value="bands" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">Groupes ({bandsPlayed?.length || 0})</TabsTrigger>
            <TabsTrigger value="reviews" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">Avis ({totalReviews})</TabsTrigger>
            <TabsTrigger value="gallery" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">Galerie ({venue?.gallery?.length || 0})</TabsTrigger>
          </TabsList>

          {/* Info Tab */}
          <TabsContent value="info">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
              <div className="md:col-span-2 space-y-6">
                {/* Badges Section */}
                {token && venue.user_id && (
                  <div className="glassmorphism rounded-2xl p-6">
                    <UserBadges userId={venue.user_id} token={token} limit={6} />
                  </div>
                )}
                
                {/* Équipements & Services Section */}
                {(venue.has_stage || venue.stage_size === "Pas de scène" || venue.has_sound_engineer || venue.has_pa_system || venue.has_lights) && (
                  <div className="glassmorphism rounded-2xl p-6 space-y-6">
                    <h2 className="font-heading font-semibold text-lg mb-4">Équipements & Services</h2>
                    
                    {/* Scène */}
                    {venue.has_stage && (
                      <div className="space-y-2">
                        <h3 className="text-primary font-medium flex items-center gap-2">
                          🎭 Scène {venue.stage_size && <span className="text-sm font-normal text-muted-foreground">({venue.stage_size})</span>}
                        </h3>
                        {venue.stage_size && (
                          <p className="text-sm text-muted-foreground">Taille : {venue.stage_size}</p>
                        )}
                      </div>
                    )}

                    {!venue.has_stage && venue.stage_size === "Pas de scène" && (
                      <p className="text-sm text-muted-foreground" data-testid="venue-no-stage">🎭 Pas de scène : les artistes jouent au sol</p>
                    )}

                    {/* Ingé son */}
                    {venue.has_sound_engineer && (
                      <div className="space-y-2">
                        <h3 className="text-secondary font-medium flex items-center gap-2">
                          🎧 Ingénieur son
                        </h3>
                        <p className="text-sm text-muted-foreground">✓ Ingénieur son disponible</p>
                      </div>
                    )}

                    {/* Sono */}
                    {venue.has_pa_system && (
                      <div className="space-y-2">
                        <h3 className="text-blue-400 font-medium flex items-center gap-2">
                          🎵 Sonorisation
                        </h3>
                        {venue.pa_mixer_name && (
                          <p className="text-sm text-muted-foreground">
                            <span className="text-white">Table de mixage :</span> {venue.pa_mixer_name}
                          </p>
                        )}
                        {venue.pa_speakers_name && (
                          <p className="text-sm text-muted-foreground">
                            <span className="text-white">Enceintes :</span> {venue.pa_speakers_name}
                          </p>
                        )}
                        {venue.pa_power && (
                          <p className="text-sm text-muted-foreground">
                            <span className="text-white">Puissance :</span> {venue.pa_power}
                          </p>
                        )}
                      </div>
                    )}

                    {/* Lights */}
                    {venue.has_lights && (
                      <div className="space-y-2">
                        <h3 className="text-purple-400 font-medium flex items-center gap-2">
                          💡 Éclairage
                        </h3>
                        {venue.has_auto_light && (
                          <p className="text-sm text-muted-foreground">✓ Auto light (jeux de lumière automatiques)</p>
                        )}
                        {venue.has_light_table && (
                          <p className="text-sm text-muted-foreground">✓ Table light (console d&apos;éclairage)</p>
                        )}
                        {!venue.has_auto_light && !venue.has_light_table && (
                          <p className="text-sm text-muted-foreground">✓ Éclairage disponible</p>
                        )}
                      </div>
                    )}
                  </div>
                )}

                {isOrganizerType(venue.venue_type) && <OrganizerPublicEvents venueId={venue.id} />}

                {venue.description && (
                  <div className="glassmorphism rounded-2xl p-6">
                    <h2 className="font-heading font-semibold text-lg mb-4">À propos</h2>
                    <p className="text-muted-foreground leading-relaxed">{venue.description}</p>
                  </div>
                )}

                {venue.music_styles?.length > 0 && (
                  <div className="glassmorphism rounded-2xl p-6">
                    <h2 className="font-heading font-semibold text-lg mb-4">Styles musicaux</h2>
                    <div className="flex flex-wrap gap-2">
                      {venue.music_styles.map((style) => (
                        <span key={style} className="px-4 py-2 bg-primary/20 text-primary rounded-full">{style}</span>
                      ))}
                    </div>
                  </div>
                )}

                {venue.equipment?.length > 0 && (
                  <div className="glassmorphism rounded-2xl p-6">
                    <h2 className="font-heading font-semibold text-lg mb-4 flex items-center gap-2">
                      <Guitar className="w-5 h-5 text-primary" /> Matériel
                    </h2>
                    <div className="flex flex-wrap gap-2">
                      {venue.equipment.map((item) => (
                        <span key={item} className="px-4 py-2 bg-muted rounded-full text-muted-foreground">{item}</span>
                      ))}
                    </div>
                  </div>
                )}

                {venue.opening_hours && (
                  <div className="glassmorphism rounded-2xl p-6">
                    <h2 className="font-heading font-semibold text-lg mb-4">Horaires</h2>
                    <p className="text-muted-foreground">{venue.opening_hours}</p>
                  </div>
                )}
              </div>

              <div className="space-y-6">
                <div className="glassmorphism rounded-2xl p-6 space-y-4">
                  <h2 className="font-heading font-semibold text-lg">Contact</h2>
                  {!venue.phone && !venue.website && !venue.facebook && !venue.instagram && (
                    <p className="text-sm text-muted-foreground" data-testid="venue-contact-messaging">Contact via la messagerie Jam Connexion</p>
                  )}
                  {venue.phone && (
                    <a href={`tel:${venue.phone}`} className="flex items-center gap-3 text-muted-foreground hover:text-white transition-colors">
                      <Phone className="w-5 h-5 text-primary" /><span>{venue.phone}</span>
                    </a>
                  )}
                  {venue.website && (
                    <a href={venue.website} target="_blank" rel="noopener noreferrer" className="flex items-center gap-3 text-muted-foreground hover:text-white transition-colors">
                      <Globe className="w-5 h-5 text-primary" /><span>Site web</span>
                    </a>
                  )}
                  {venue.facebook && (
                    <a href={venue.facebook} target="_blank" rel="noopener noreferrer" className="flex items-center gap-3 text-muted-foreground hover:text-white transition-colors">
                      <Facebook className="w-5 h-5 text-blue-500" /><span>Facebook</span>
                    </a>
                  )}
                  {venue.instagram && (
                    <a href={`https://instagram.com/${venue.instagram.replace('@', '')}`} target="_blank" rel="noopener noreferrer" className="flex items-center gap-3 text-muted-foreground hover:text-white transition-colors">
                      <Instagram className="w-5 h-5 text-pink-500" /><span>{venue.instagram}</span>
                    </a>
                  )}
                </div>
              </div>
            </div>
          </TabsContent>

          {/* Jams Tab */}
          <TabsContent value="jams">
            {jams.length === 0 ? (
              <div className="text-center py-12 text-muted-foreground glassmorphism rounded-2xl">
                <CalendarIcon className="w-12 h-12 mx-auto mb-4 opacity-50" />
                <p>Aucun boeuf musical à venir</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {sortEventsUpcomingFirst(jams).map((jam) => {
                  const past = isEventPast(jam);
                  return (
                  <div key={jam.id} className={`glassmorphism rounded-xl p-5 transition-all ${past ? pastEventCardClass : ''}`}>
                    {past && (
                      <div className="inline-block mb-2 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-white/10 text-muted-foreground uppercase tracking-wide">
                        Événement terminé
                      </div>
                    )}
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex-1">
                        <p className="font-heading font-semibold text-lg">{jam.date}</p>
                        <p className="text-muted-foreground">{jam.start_time} - {jam.end_time}</p>
                      </div>
                      {jam.participants_count !== undefined && (
                        <div className="px-3 py-1 bg-purple-500/20 text-purple-400 rounded-full text-sm font-semibold flex items-center gap-1">
                          <Users className="w-4 h-4" />
                          {jam.participants_count}
                        </div>
                      )}
                    </div>
                    <p className="text-sm mt-2" data-testid={`jam-organizer-${jam.id}`}>
                      {jam.jam_host_name && ((jam.organizer_type === "host" && jam.jam_host_status === "accepted") || jam.organizer_type === "external") ? (
                        <span className="text-amber-300">🎤 Animé par <strong>{jam.jam_host_name}</strong></span>
                      ) : (
                        <span className="text-muted-foreground">🏠 Organisé par l'établissement</span>
                      )}
                    </p>
                    <div className="flex flex-wrap gap-2 mt-3">
                      {jam.music_styles.map((s) => <span key={s} className="px-2 py-1 bg-primary/20 text-primary text-xs rounded-full">{s}</span>)}
                    </div>
                    {jam.has_instruments && jam.instruments_available && jam.instruments_available.length > 0 && (
                      <p className="text-sm text-secondary mt-2">🎸 {jam.instruments_available.join(", ")}</p>
                    )}
                    {jam.has_instruments && (!jam.instruments_available || jam.instruments_available.length === 0) && (
                      <p className="text-sm text-secondary mt-2">🎸 Instruments sur place</p>
                    )}
                    {jam.has_pa_system && <p className="text-sm text-secondary">🔊 Sono disponible</p>}
                    {jam.rules && (
                      <div className="mt-3 pt-3 border-t border-white/10">
                        <p className="text-sm text-muted-foreground"><strong>Règlement:</strong> {jam.rules}</p>
                      </div>
                    )}
                    
                    {/* Calendar button - available for everyone */}
                    <div className="mt-4 flex gap-2">
                      <Button
                        size="sm"
                        variant="outline"
                        className="h-8 text-xs"
                        onClick={() => addToCalendar({
                          id: jam.id,
                          title: 'Bœuf musical',
                          date: jam.date,
                          start_time: jam.start_time,
                          end_time: jam.end_time,
                          type: 'jam'
                        })}
                      >
                        <CalendarIcon className="w-3 h-3 mr-1" />
                        Ajouter au calendrier
                      </Button>
                      
                      {(user?.role === "musician" || user?.role === "melomane") && !past && (
                        <JoinEventButton 
                          event={{ ...jam, type: 'jam' }}
                          venueId={id}
                          token={token}
                          currentParticipation={myParticipations.find(p => p.event_id === jam.id && p.event_type === 'jam')}
                          onParticipationChange={handleParticipationChange}
                          loadingParticipations={loadingParticipations}
                        />
                      )}
                    </div>
                  </div>
                  );
                })}
              </div>
            )}
          </TabsContent>

          {/* Concerts Tab */}
          <TabsContent value="concerts">
            {concerts.length === 0 ? (
              <div className="text-center py-12 text-muted-foreground glassmorphism rounded-2xl">
                <Music className="w-12 h-12 mx-auto mb-4 opacity-50" />
                <p>Aucun concert à venir</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {sortEventsUpcomingFirst(concerts).map((concert) => {
                  const past = isEventPast(concert);
                  return (
                  <div key={concert.id} className={`glassmorphism rounded-xl p-5 transition-all ${past ? pastEventCardClass : ''}`}>
                    {past && (
                      <div className="inline-block mb-2 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-white/10 text-muted-foreground uppercase tracking-wide">
                        Événement terminé
                      </div>
                    )}
                    <p className="font-heading font-semibold text-lg">{concert.title || "Concert"}</p>
                    <p className="text-muted-foreground">{concert.date} à {concert.start_time}</p>
                    {concert.bands?.length > 0 && (
                      <div className="mt-3">
                        <p className="text-sm text-muted-foreground mb-1">Artistes:</p>
                        {concert.bands.map((b) => (
                          <div key={b.name || b.id || Math.random()} className="flex items-center gap-2">
                            <span className="text-white font-medium">{b.name}</span>
                            {b.facebook && <a href={b.facebook} target="_blank" rel="noopener noreferrer"><Facebook className="w-4 h-4 text-blue-500" /></a>}
                            {b.instagram && <a href={b.instagram} target="_blank" rel="noopener noreferrer"><Instagram className="w-4 h-4 text-pink-500" /></a>}
                          </div>
                        ))}
                      </div>
                    )}
                    {concert.price && <p className="text-sm text-secondary mt-2">{concert.price}</p>}
                    {concert.description && <p className="text-sm text-muted-foreground mt-2">{concert.description}</p>}
                    {concert.instruments_available?.length > 0 && <p className="text-sm text-secondary mt-2">🎸 Sur place : {concert.instruments_available.join(", ")}</p>}
                    
                    {/* Afficher le nombre de participants */}
                    <p className="text-sm text-green-400 mt-2">
                      👥 {concert.participants_count || 0} participant{(concert.participants_count || 0) > 1 ? 's' : ''}
                    </p>
                    
                    {/* Calendar button - available for everyone */}
                    <div className="mt-4 flex gap-2 flex-wrap">
                      <Button
                        size="sm"
                        variant="outline"
                        className="h-8 text-xs"
                        onClick={() => addToCalendar({
                          id: concert.id,
                          title: concert.title || 'Concert',
                          date: concert.date,
                          start_time: concert.start_time,
                          end_time: concert.end_time,
                          type: 'concert'
                        })}
                      >
                        <CalendarIcon className="w-3 h-3 mr-1" />
                        Ajouter au calendrier
                      </Button>
                      
                      {/* Bouton "Je participe" pour les musiciens et mélomanes */}
                      {(user?.role === "musician" || user?.role === "melomane") && !past && (
                        <JoinEventButton 
                          event={{ ...concert, type: 'concert' }}
                          venueId={id}
                          token={token}
                          currentParticipation={myParticipations.find(p => p.event_id === concert.id && p.event_type === 'concert')}
                          onParticipationChange={handleParticipationChange}
                          loadingParticipations={loadingParticipations}
                        />
                      )}
                    </div>
                  </div>
                  );
                })}
              </div>
            )}
          </TabsContent>

          {/* Build 281 — Karaoké */}
          <TabsContent value="karaoke">
            {karaokes.length === 0 ? (
              <div className="text-center py-12 text-muted-foreground glassmorphism rounded-2xl">
                <Music className="w-12 h-12 mx-auto mb-4 opacity-50" />
                <p>Aucun karaoké pour le moment</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {sortEventsUpcomingFirst(karaokes).map((concert) => {
                  const past = isEventPast(concert);
                  return (
                  <div key={concert.id} className={`glassmorphism rounded-xl p-5 transition-all ${past ? pastEventCardClass : ''}`}>
                    {past && (
                      <div className="inline-block mb-2 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-white/10 text-muted-foreground uppercase tracking-wide">
                        Événement terminé
                      </div>
                    )}
                    <p className="font-heading font-semibold text-lg">{concert.title || "Karaoké"}</p>
                    <p className="text-muted-foreground">{concert.date} à {concert.start_time}</p>
                    {concert.bands?.length > 0 && (
                      <div className="mt-3">
                        <p className="text-sm text-muted-foreground mb-1">Artistes:</p>
                        {concert.bands.map((b) => (
                          <div key={b.name || b.id || Math.random()} className="flex items-center gap-2">
                            <span className="text-white font-medium">{b.name}</span>
                            {b.facebook && <a href={b.facebook} target="_blank" rel="noopener noreferrer"><Facebook className="w-4 h-4 text-blue-500" /></a>}
                            {b.instagram && <a href={b.instagram} target="_blank" rel="noopener noreferrer"><Instagram className="w-4 h-4 text-pink-500" /></a>}
                          </div>
                        ))}
                      </div>
                    )}
                    {concert.price && <p className="text-sm text-secondary mt-2">{concert.price}</p>}
                    {concert.description && <p className="text-sm text-muted-foreground mt-2">{concert.description}</p>}
                    {concert.instruments_available?.length > 0 && <p className="text-sm text-secondary mt-2">🎸 Sur place : {concert.instruments_available.join(", ")}</p>}
                    
                    {/* Afficher le nombre de participants */}
                    <p className="text-sm text-green-400 mt-2">
                      👥 {concert.participants_count || 0} participant{(concert.participants_count || 0) > 1 ? 's' : ''}
                    </p>
                    
                    {/* Calendar button - available for everyone */}
                    <div className="mt-4 flex gap-2 flex-wrap">
                      <Button
                        size="sm"
                        variant="outline"
                        className="h-8 text-xs"
                        onClick={() => addToCalendar({
                          id: concert.id,
                          title: concert.title || 'Karaoké',
                          date: concert.date,
                          start_time: concert.start_time,
                          end_time: concert.end_time,
                          type: 'karaoke'
                        })}
                      >
                        <CalendarIcon className="w-3 h-3 mr-1" />
                        Ajouter au calendrier
                      </Button>
                      
                      {/* Bouton "Je participe" pour les musiciens et mélomanes */}
                      {(user?.role === "musician" || user?.role === "melomane") && !past && (
                        <JoinEventButton 
                          event={{ ...concert, type: 'karaoke' }}
                          venueId={id}
                          token={token}
                          currentParticipation={myParticipations.find(p => p.event_id === concert.id && p.event_type === 'karaoke')}
                          onParticipationChange={handleParticipationChange}
                          loadingParticipations={loadingParticipations}
                        />
                      )}
                    </div>
                  </div>
                  );
                })}
              </div>
            )}
          </TabsContent>

          {/* Build 281 — Spectacle */}
          <TabsContent value="spectacle">
            {spectacles.length === 0 ? (
              <div className="text-center py-12 text-muted-foreground glassmorphism rounded-2xl">
                <Music className="w-12 h-12 mx-auto mb-4 opacity-50" />
                <p>Aucun spectacle pour le moment</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {sortEventsUpcomingFirst(spectacles).map((concert) => {
                  const past = isEventPast(concert);
                  return (
                  <div key={concert.id} className={`glassmorphism rounded-xl p-5 transition-all ${past ? pastEventCardClass : ''}`}>
                    {past && (
                      <div className="inline-block mb-2 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-white/10 text-muted-foreground uppercase tracking-wide">
                        Événement terminé
                      </div>
                    )}
                    <p className="font-heading font-semibold text-lg">{concert.title || "Spectacle"}</p>
                    <p className="text-muted-foreground">{concert.date} à {concert.start_time}</p>
                    {concert.bands?.length > 0 && (
                      <div className="mt-3">
                        <p className="text-sm text-muted-foreground mb-1">Artistes:</p>
                        {concert.bands.map((b) => (
                          <div key={b.name || b.id || Math.random()} className="flex items-center gap-2">
                            <span className="text-white font-medium">{b.name}</span>
                            {b.facebook && <a href={b.facebook} target="_blank" rel="noopener noreferrer"><Facebook className="w-4 h-4 text-blue-500" /></a>}
                            {b.instagram && <a href={b.instagram} target="_blank" rel="noopener noreferrer"><Instagram className="w-4 h-4 text-pink-500" /></a>}
                          </div>
                        ))}
                      </div>
                    )}
                    {concert.price && <p className="text-sm text-secondary mt-2">{concert.price}</p>}
                    {concert.description && <p className="text-sm text-muted-foreground mt-2">{concert.description}</p>}
                    {concert.instruments_available?.length > 0 && <p className="text-sm text-secondary mt-2">🎸 Sur place : {concert.instruments_available.join(", ")}</p>}
                    
                    {/* Afficher le nombre de participants */}
                    <p className="text-sm text-green-400 mt-2">
                      👥 {concert.participants_count || 0} participant{(concert.participants_count || 0) > 1 ? 's' : ''}
                    </p>
                    
                    {/* Calendar button - available for everyone */}
                    <div className="mt-4 flex gap-2 flex-wrap">
                      <Button
                        size="sm"
                        variant="outline"
                        className="h-8 text-xs"
                        onClick={() => addToCalendar({
                          id: concert.id,
                          title: concert.title || 'Spectacle',
                          date: concert.date,
                          start_time: concert.start_time,
                          end_time: concert.end_time,
                          type: 'spectacle'
                        })}
                      >
                        <CalendarIcon className="w-3 h-3 mr-1" />
                        Ajouter au calendrier
                      </Button>
                      
                      {/* Bouton "Je participe" pour les musiciens et mélomanes */}
                      {(user?.role === "musician" || user?.role === "melomane") && !past && (
                        <JoinEventButton 
                          event={{ ...concert, type: 'spectacle' }}
                          venueId={id}
                          token={token}
                          currentParticipation={myParticipations.find(p => p.event_id === concert.id && p.event_type === 'spectacle')}
                          onParticipationChange={handleParticipationChange}
                          loadingParticipations={loadingParticipations}
                        />
                      )}
                    </div>
                  </div>
                  );
                })}
              </div>
            )}
          </TabsContent>

          {/* Planning/Applications Tab */}
          <TabsContent value="planning">
            {(openSlots.length === 0 && myApplicationsSorted.length === 0) ? (
              <div className="text-center py-12 text-muted-foreground glassmorphism rounded-2xl">
                <Send className="w-12 h-12 mx-auto mb-4 opacity-50" />
                <p>Cet établissement n&apos;a pas de créneau ouvert pour le moment.</p>
              </div>
            ) : (
              <div className="space-y-4">
                {/* Toggle View Button */}
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-heading font-semibold text-lg flex items-center gap-2">
                      📢 Créneaux ouverts
                      <span className="px-2.5 py-0.5 rounded-xl bg-primary text-white text-sm font-semibold">
                        {openSlots.length}
                      </span>
                    </h3>
                    <p className="text-sm text-muted-foreground">
                      L&apos;établissement recherche des musiciens sur ces créneaux. Postulez directement !
                    </p>
                  </div>
                  {openSlots.length > 0 && (
                    <Button 
                      onClick={() => setShowCalendarView(!showCalendarView)}
                      variant="outline"
                      className="rounded-full gap-2"
                    >
                      <CalendarIcon className="w-4 h-4" />
                      {showCalendarView ? "Vue liste" : "Vue calendrier"}
                    </Button>
                  )}
                </div>

                {/* Legend */}
                {showCalendarView && (
                  <div className="flex flex-wrap gap-4 text-sm glassmorphism rounded-xl p-4">
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 bg-red-500/20 border-2 border-red-500 rounded"></div>
                      <span>Événement programmé</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 bg-green-500/20 border-2 border-green-500 rounded"></div>
                      <span>Vous avez candidaté</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 bg-yellow-500/20 border-2 border-yellow-500 rounded"></div>
                      <span>Créneau disponible</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <div className="w-4 h-4 bg-white/5 border border-white/10 rounded"></div>
                      <span>Date non attribuée</span>
                    </div>
                  </div>
                )}

                {showCalendarView ? (
                  /* Calendar View */
                  <div className="relative">
                    <div className="glassmorphism rounded-2xl p-6">
                      <Calendar
                        currentMonth={currentMonth}
                        onMonthChange={setCurrentMonth}
                        onDateClick={(dateStr) => {
                          setSelectedDate(dateStr);
                          const slot = planningSlots.find(s => s.date === dateStr);
                          if (slot) {
                            setSelectedSlotForPreview(slot);
                          }
                        }}
                        bookedDates={[
                          ...jams.map(j => j.date),
                          ...concerts.map(c => c.date),
                          ...karaokes.map(k => k.date),
                          ...spectacles.map(s => s.date)
                        ]}
                        eventsByDate={{}}
                        planningSlots={planningSlots}
                        myApplications={myApplications}
                      />
                    </div>

                    {/* Slot Preview Card Overlay */}
                    {selectedSlotForPreview && (
                      <div className="absolute inset-0 flex items-center justify-center z-50 bg-black/50 backdrop-blur-sm rounded-2xl p-4">
                        <div className="glassmorphism rounded-xl p-6 max-w-lg w-full shadow-2xl border-2 border-primary/30 max-h-[80vh] overflow-y-auto">
                          {/* Close button */}
                          <button 
                            onClick={() => setSelectedSlotForPreview(null)}
                            className="absolute top-4 right-4 text-muted-foreground hover:text-foreground transition-colors"
                          >
                            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                            </svg>
                          </button>

                          <div className="space-y-4">
                            <div>
                              <div className="flex items-center justify-between mb-2">
                                <p className="font-heading font-semibold text-2xl">{selectedSlotForPreview.date}</p>
                                {myApplications.some(app => app.planning_slot_id === selectedSlotForPreview.id) && (
                                  <span className="px-3 py-1 bg-green-500/20 text-green-500 text-sm rounded-full">
                                    ✓ Candidaté
                                  </span>
                                )}
                              </div>
                              {selectedSlotForPreview.time && <p className="text-primary text-lg">🕐 {selectedSlotForPreview.time}</p>}
                              {selectedSlotForPreview.title && <p className="text-lg font-medium mt-2">{selectedSlotForPreview.title}</p>}
                            </div>
                            
                            {selectedSlotForPreview.music_styles && selectedSlotForPreview.music_styles.length > 0 && (
                              <div className="flex flex-wrap gap-2">
                                {selectedSlotForPreview.music_styles.map((s) => (
                                  <span key={s} className="px-3 py-1 bg-secondary/20 text-secondary text-sm rounded-full">{s}</span>
                                ))}
                              </div>
                            )}
                            
                            <div className="space-y-2 text-sm">
                              {selectedSlotForPreview.expected_band_style && (
                                <p className="text-muted-foreground">🎸 Style recherché: {selectedSlotForPreview.expected_band_style}</p>
                              )}
                              {attendanceLabel(selectedSlotForPreview) && (
                                <p className="text-muted-foreground">{attendanceLabel(selectedSlotForPreview)}</p>
                              )}
                              {paymentLabel(selectedSlotForPreview) && (
                                <p className="text-green-400 font-semibold">💰 {paymentLabel(selectedSlotForPreview)}</p>
                              )}
                              {selectedSlotForPreview.has_catering && (
                                <p className="text-muted-foreground">{cateringLabel(selectedSlotForPreview)}</p>
                              )}
                              {selectedSlotForPreview.has_accommodation && (
                                <p className="text-muted-foreground">🛏️ Hébergement disponible</p>
                              )}
                            </div>
                            
                            {selectedSlotForPreview.description && (
                              <div className="border-t border-white/10 pt-4">
                                <p className="text-sm text-muted-foreground">{selectedSlotForPreview.description}</p>
                              </div>
                            )}

                            {/* Action Buttons */}
                            <div className="flex gap-3 pt-4">
                              <Button 
                                onClick={() => setSelectedSlotForPreview(null)}
                                variant="outline"
                                className="flex-1 rounded-full"
                              >
                                Fermer
                              </Button>
                              <Button 
                                onClick={() => {
                                  openApplyDialog(selectedSlotForPreview);
                                  setSelectedSlotForPreview(null);
                                }}
                                className="flex-1 bg-secondary hover:bg-secondary/90 rounded-full gap-2"
                                disabled={myApplications.some(app => app.planning_slot_id === selectedSlotForPreview.id)}
                              >
                                <Send className="w-4 h-4" />
                                {myApplications.some(app => app.planning_slot_id === selectedSlotForPreview.id) ? "Déjà candidaté" : "Postuler"}
                              </Button>
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  /* List View */
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {openSlots.length === 0 ? (
                      <div className="col-span-full text-center py-8 text-muted-foreground italic">
                        Aucun créneau ouvert pour le moment.
                      </div>
                    ) : openSlots.map((slot) => {
                      const hasApplied = false; // Already filtered out from openSlots
                      const isBooked = [
                        ...jams.map(j => j.date),
                        ...concerts.map(c => c.date),
                        ...karaokes.map(k => k.date),
                        ...spectacles.map(s => s.date)
                      ].includes(slot.date);

                      return (
                        <div key={slot.id} className={`glassmorphism rounded-xl p-5 ${hasApplied ? 'border-2 border-green-500' : isBooked ? 'border-2 border-red-500' : ''}`}>
                          <div className="space-y-3">
                            <div>
                              <div className="flex items-center justify-between">
                                <p className="font-heading font-semibold text-lg">{slot.date}</p>
                                {hasApplied && (
                                  <span className="px-2 py-1 bg-green-500/20 text-green-500 text-xs rounded-full">
                                    ✓ Candidaté
                                  </span>
                                )}
                                {isBooked && !hasApplied && (
                                  <span className="px-2 py-1 bg-red-500/20 text-red-500 text-xs rounded-full">
                                    Réservé
                                  </span>
                                )}
                              </div>
                              {slot.time && <p className="text-primary text-sm">🕐 {slot.time}</p>}
                              {slot.title && <p className="text-sm font-medium mt-1">{slot.title}</p>}
                            </div>
                            
                            {slot.music_styles && slot.music_styles.length > 0 && (
                              <div className="flex flex-wrap gap-2">
                                {slot.music_styles.map((s) => <span key={s} className="px-2 py-1 bg-secondary/20 text-secondary text-xs rounded-full">{s}</span>)}
                              </div>
                            )}
                            
                            <div className="space-y-1 text-sm">
                              {/* Badge GUSO retiré des vues publiques (Build 93 — confidentialité)
                                  Il reste visible uniquement côté venue propriétaire et compta musicien */}
                              {slot.expected_band_style && (
                                <p className="text-muted-foreground">🎸 Style recherché: {slot.expected_band_style}</p>
                              )}
                              {attendanceLabel(slot) && (
                                <p className="text-muted-foreground">{attendanceLabel(slot)}</p>
                              )}
                              {paymentLabel(slot) && (
                                <p className="text-green-400">💰 {paymentLabel(slot)}</p>
                              )}
                              {slot.has_catering && (
                                <p className="text-muted-foreground" data-testid={`slot-catering-${slot.id}`}>{cateringLabel(slot)}</p>
                              )}
                              {slot.has_accommodation && (
                                <p className="text-muted-foreground">🛏️ Hébergement disponible</p>
                              )}
                            </div>
                            
                            {slot.description && (
                              <p className="text-sm text-muted-foreground border-t border-white/10 pt-3">{slot.description}</p>
                            )}
                          </div>
                          
                          <Button 
                            onClick={() => openApplyDialog(slot)} 
                            className="w-full mt-4 bg-secondary hover:bg-secondary/90 rounded-full gap-2" 
                            data-testid={`apply-btn-${slot.id}`}
                            disabled={hasApplied}
                          >
                            <Send className="w-4 h-4" /> {hasApplied ? "Déjà candidaté" : "Postuler"}
                          </Button>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            )}

            {/* Build 152.7 — Section "Mes candidatures" (sous les créneaux ouverts) */}
            {myApplicationsSorted.length > 0 && (
              <div className="mt-8 space-y-3" data-testid="my-applications-section">
                <div>
                  <h3 className="font-heading font-semibold text-lg flex items-center gap-2">
                    📋 Mes candidatures
                    <span className="px-2.5 py-0.5 rounded-xl bg-white/10 text-white text-sm font-semibold">
                      {myApplicationsSorted.length}
                    </span>
                  </h3>
                  <p className="text-sm text-muted-foreground">
                    Suivi de vos candidatures envoyées à cet établissement.
                  </p>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {myApplicationsSorted.map((app) => {
                    const statusMeta = {
                      pending:   { label: "En attente", cls: "bg-yellow-500/20 text-yellow-300 border-yellow-500/40" },
                      accepted:  { label: "Acceptée",   cls: "bg-green-500/20 text-green-300 border-green-500/40" },
                      refused:   { label: "Refusée",    cls: "bg-red-500/20 text-red-300 border-red-500/40" },
                      cancelled: { label: "Annulée",    cls: "bg-gray-500/20 text-gray-300 border-gray-500/40" },
                    }[app.status] || { label: app.status || "—", cls: "bg-white/10 text-white/70 border-white/20" };

                    const cxlStatus = app.cancellation_status;
                    return (
                      <div
                        key={app.id}
                        data-testid="my-application-card"
                        className="glassmorphism rounded-xl p-4 space-y-2 border border-white/5"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div className="min-w-0 flex-1">
                            <p className="font-semibold truncate">
                              {app.slot_date}
                              {app.slot_start_time && (
                                <span className="text-primary text-sm ml-2">🕐 {app.slot_start_time}</span>
                              )}
                            </p>
                            {app.band_name && (
                              <p className="text-xs text-muted-foreground truncate">
                                🎸 {app.band_name}{app.band_type ? ` (${app.band_type})` : ''}
                              </p>
                            )}
                          </div>
                          <span className={`text-xs px-2 py-0.5 rounded-full border whitespace-nowrap ${statusMeta.cls}`}>
                            {statusMeta.label}
                          </span>
                        </div>

                        {/* Bandeau demande d'annulation en cours */}
                        {cxlStatus === "requested" && (
                          <div className="text-xs px-2 py-1 rounded-md bg-orange-500/10 border border-orange-500/30 text-orange-300">
                            🟠 Demande d&apos;annulation en attente de validation
                          </div>
                        )}
                        {cxlStatus === "refused" && app.cancellation_message && (
                          <div className="text-xs px-2 py-1 rounded-md bg-red-500/10 border border-red-500/30 text-red-300">
                            ❌ Annulation refusée — « {app.cancellation_message} »
                          </div>
                        )}
                        {cxlStatus === "approved" && app.cancellation_message && (
                          <div className="text-xs px-2 py-1 rounded-md bg-emerald-500/10 border border-emerald-500/30 text-emerald-300">
                            ✅ Annulation validée — « {app.cancellation_message} »
                          </div>
                        )}

                        {app.message && (
                          <p className="text-xs text-muted-foreground italic truncate" title={app.message}>
                            💬 {app.message}
                          </p>
                        )}

                        {/* Bouton "Annuler ma candidature" — Build 152.8 */}
                        {(app.status === "pending" || app.status === "accepted") &&
                          app.cancellation_status !== "requested" &&
                          app.cancellation_status !== "approved" && (
                            <div className="pt-1 flex justify-end">
                              <Button
                                type="button"
                                variant="outline"
                                size="sm"
                                onClick={() => {
                                  setCancelDialogApp(app);
                                  setCancelReason("");
                                }}
                                data-testid="cancel-my-application-btn"
                                className="text-xs rounded-full border-red-500/40 text-red-300 hover:bg-red-500/10 hover:text-red-200"
                              >
                                <X className="w-3 h-3 mr-1" />
                                {app.status === "pending" ? "Annuler ma candidature" : "Demander l'annulation"}
                              </Button>
                            </div>
                          )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Build 152.8 — Modal d'annulation de candidature */}
            <Dialog open={!!cancelDialogApp} onOpenChange={(open) => { if (!open) { setCancelDialogApp(null); setCancelReason(""); } }}>
              <DialogContent className="glassmorphism border-white/10 max-w-md" data-testid="cancel-application-dialog">
                <DialogHeader>
                  <DialogTitle>
                    {cancelDialogApp?.status === "pending"
                      ? "Annuler ma candidature"
                      : "Demander l'annulation"}
                  </DialogTitle>
                </DialogHeader>
                <div className="space-y-4 mt-2">
                  {cancelDialogApp && (
                    <div className="p-3 rounded-xl bg-black/30 border-l-4 border-primary text-sm">
                      <p className="font-semibold">{cancelDialogApp.slot_date}
                        {cancelDialogApp.slot_start_time && <span className="text-primary ml-2">🕐 {cancelDialogApp.slot_start_time}</span>}
                      </p>
                      {cancelDialogApp.band_name && (
                        <p className="text-xs text-muted-foreground mt-1">🎸 {cancelDialogApp.band_name}</p>
                      )}
                    </div>
                  )}

                  {cancelDialogApp?.status === "accepted" && (
                    <div className="text-xs px-3 py-2 rounded-md bg-orange-500/10 border border-orange-500/30 text-orange-300">
                      🟠 L&apos;établissement devra valider votre demande d&apos;annulation. Vous serez notifié de sa réponse.
                    </div>
                  )}

                  <div className="space-y-2">
                    <label className="text-sm font-medium">
                      Raison (optionnel)
                    </label>
                    <Textarea
                      value={cancelReason}
                      onChange={(e) => setCancelReason(e.target.value.slice(0, 500))}
                      placeholder="Expliquez brièvement pourquoi vous souhaitez annuler…"
                      rows={4}
                      maxLength={500}
                      className="bg-black/30 border-white/10 resize-none"
                      data-testid="cancel-reason-textarea"
                    />
                    <p className="text-xs text-muted-foreground text-right">
                      {cancelReason.length}/500
                    </p>
                  </div>

                  <div className="flex gap-2 justify-end pt-2">
                    <Button
                      variant="outline"
                      onClick={() => { setCancelDialogApp(null); setCancelReason(""); }}
                      disabled={cancelling}
                      className="rounded-full"
                    >
                      Annuler
                    </Button>
                    <Button
                      onClick={handleCancelMyApplication}
                      disabled={cancelling}
                      data-testid="confirm-cancel-application-btn"
                      className="rounded-full bg-red-500 hover:bg-red-600 text-white"
                    >
                      {cancelling ? "Envoi…" :
                        (cancelDialogApp?.status === "pending" ? "Confirmer l'annulation" : "Envoyer la demande")}
                    </Button>
                  </div>
                </div>
              </DialogContent>
            </Dialog>


            {/* Application Dialog */}
            <Dialog open={showApplyDialog} onOpenChange={setShowApplyDialog}>
              <DialogContent className="glassmorphism border-white/10 max-w-2xl max-h-[90vh] overflow-y-auto">
                <DialogHeader><DialogTitle>Postuler pour le {selectedSlot?.date}</DialogTitle></DialogHeader>
                <div className="space-y-4 mt-4">
                  {(() => {
                    const cats = selectedSlot?.artist_categories || [];
                    if (!cats.length && detectFormationType(selectedSlot) === 'any') {
                      return (
                        <div className="p-3 rounded-md bg-blue-500/10 border border-blue-500/30 text-sm" data-testid="apply-formation-info">
                          🎵 Ce créneau accepte toutes les formations
                        </div>
                      );
                    }
                    return (
                      <div className="p-3 rounded-md bg-yellow-500/10 border border-yellow-500/30 text-sm" data-testid="apply-formation-info">
                        Formation recherchée : <strong>{cats.length ? cats.join(', ') : formationLabel(detectFormationType(selectedSlot))}</strong>. Les projets qui ne correspondent pas sont verrouillés.
                      </div>
                    );
                  })()}

                  <div className="space-y-2">
                    <Label>Sélectionnez votre groupe ou projet solo *</Label>
                    {(() => {
                      const artistType = musicianProfile?.artist_type;
                      const selfCompat = checkSlotCompat(null, selectedSlot, artistType);
                      const bands = musicianProfile?.bands || [];
                      const bandCompat = bands.map((b) => checkSlotCompat(b, selectedSlot, artistType));
                      const anyCompatible = selfCompat.compatible || bandCompat.some((c) => c.compatible);
                      return (
                        <>
                          <select
                            value={selectedBandOrSolo}
                            onChange={(e) => handleBandSelection(e.target.value)}
                            className="w-full h-10 px-3 bg-black/20 border border-white/10 rounded-md text-white"
                            data-testid="apply-band-select"
                          >
                            <option value="">-- Choisissez --</option>
                            <option value="solo" disabled={!selfCompat.compatible} data-testid="apply-option-solo">
                              {selfCompat.compatible ? '' : '🔒 '}🎤 En mon nom : {musicianProfile?.pseudo || "Artiste"}{artistType && artistType !== "Musicien" ? ` (${artistType})` : ""}{!selfCompat.compatible ? ` — ${selfCompat.reason}` : ''}
                            </option>
                            {bands.map((band, idx) => {
                              const { compatible, reason } = bandCompat[idx];
                              const emoji = band.band_type === 'Solo' ? '🎤' : '🎸';
                              return (
                                <option key={band.id || idx} value={band.name} disabled={!compatible} title={reason || ''}>
                                  {compatible ? '' : '🔒 '}{emoji} {band.name}{band.band_type ? ` (${band.band_type})` : ''}{!compatible && reason ? ` — ${reason}` : ''}
                                </option>
                              );
                            })}
                          </select>
                          {!anyCompatible && (
                            <div className="mt-2 p-3 rounded-md bg-orange-500/10 border border-orange-500/30 text-sm" data-testid="apply-no-compatible-project">
                              Aucun de vos projets ne correspond à la formation recherchée.
                              <br />
                              <a href="/musician" className="text-primary underline">Créer ou compléter un projet</a>
                            </div>
                          )}
                        </>
                      );
                    })()}
                    <p className="text-xs text-muted-foreground">
                      Vous ne pouvez postuler qu&apos;avec vos propres groupes ou votre projet solo
                    </p>
                  </div>

                  {/* Display band/solo card if selected */}
                  {selectedBandOrSolo && applicationForm.band_name && (
                    <div className="p-4 bg-black/20 border border-white/10 rounded-xl space-y-3">
                      <div className="flex items-start gap-4">
                        {applicationForm.band_photo ? (
                          <LazyImage 
                            src={applicationForm.band_photo} 
                            alt={applicationForm.band_name}
                            className="w-20 h-20 rounded-lg object-cover"
                          />
                        ) : (
                          <div className="w-20 h-20 rounded-lg bg-gradient-to-br from-primary/30 to-secondary/30 flex items-center justify-center">
                            <Music className="w-10 h-10 text-primary" />
                          </div>
                        )}
                        <div className="flex-1">
                          <h3 className="font-heading font-semibold text-lg">{applicationForm.band_name}</h3>
                          {applicationForm.music_style && (
                            <p className="text-sm text-primary">{applicationForm.music_style}</p>
                          )}
                          {selectedBandOrSolo !== "solo" && musicianProfile?.bands && (
                            (() => {
                              const band = musicianProfile.bands.find(b => b.name === selectedBandOrSolo);
                              return band && (
                                <div className="flex flex-wrap gap-2 mt-1 text-xs text-muted-foreground">
                                  {band.band_type && <span>• {band.band_type}</span>}
                                  {band.members_count && <span>• {band.members_count} membres</span>}
                                  {band.has_sound_engineer && <span>• Ingé son</span>}
                                  {band.show_duration && <span>• {band.show_duration}</span>}
                                </div>
                              );
                            })()
                          )}
                        </div>
                      </div>
                      {applicationForm.description && (
                        <p className="text-sm text-muted-foreground">{applicationForm.description}</p>
                      )}
                      {(applicationForm.links.facebook || applicationForm.links.instagram || applicationForm.links.youtube) && (
                        <div className="flex gap-2">
                          {applicationForm.links.facebook && (
                            <a href={applicationForm.links.facebook} target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-primary">
                              <Facebook className="w-4 h-4" />
                            </a>
                          )}
                          {applicationForm.links.instagram && (
                            <a href={applicationForm.links.instagram} target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-primary">
                              <Instagram className="w-4 h-4" />
                            </a>
                          )}
                          {applicationForm.links.youtube && (
                            <a href={applicationForm.links.youtube} target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-primary">
                              <Music className="w-4 h-4" />
                            </a>
                          )}
                        </div>
                      )}
                    </div>
                  )}

                  <div className="space-y-2">
                    <Label>Message supplémentaire (optionnel)</Label>
                    <Textarea 
                      value={applicationForm.description} 
                      onChange={(e) => setApplicationForm({ ...applicationForm, description: e.target.value })} 
                      className="bg-black/20 border-white/10" 
                      rows={3}
                      placeholder="Ajoutez un message personnalisé pour l'établissement..."
                    />
                  </div>

                  <Button 
                    onClick={submitApplication} 
                    className="w-full bg-secondary hover:bg-secondary/90 rounded-full"
                    disabled={!selectedBandOrSolo}
                  >
                    Envoyer ma candidature
                  </Button>
                </div>
              </DialogContent>
            </Dialog>
          </TabsContent>

          {/* Bands Tab */}
          <TabsContent value="bands">
            <div className="glassmorphism rounded-2xl p-6">
              <div className="flex items-center justify-between mb-6">
                <div>
                  <h2 className="font-heading font-semibold text-xl mb-2">🎸 Groupes qui ont joué ici</h2>
                  <p className="text-muted-foreground text-sm">
                    Découvrez les groupes qui se sont produits dans ce lieu
                  </p>
                </div>
              </div>

              {loadingBands ? (
                <div className="flex items-center justify-center py-12">
                  <Loader2 className="w-8 h-8 animate-spin text-primary" />
                </div>
              ) : bandsPlayed.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground">
                  <Music className="w-12 h-12 mx-auto mb-4 opacity-50" />
                  <p>Aucun groupe n&apos;a encore joué dans ce lieu</p>
                  <p className="text-sm mt-2">Les groupes apparaîtront ici après leurs concerts</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {bandsPlayed.map((band) => (
                    <div key={band.name || band.id || Math.random()} className="card-venue p-5 hover:border-primary/30 transition-all">
                      <div className="flex flex-col items-center text-center">
                        {band.photo ? (
                          <LazyImage 
                            src={band.photo} 
                            alt={band.band_name} 
                            className="w-24 h-24 rounded-full object-cover mb-4"
                          />
                        ) : (
                          <div className="w-24 h-24 rounded-full bg-gradient-to-br from-primary/30 to-secondary/30 flex items-center justify-center mb-4">
                            <Music className="w-12 h-12 text-primary" />
                          </div>
                        )}
                        
                        <h3 className="font-heading font-semibold text-lg mb-2">{band.band_name}</h3>
                        
                        {band.description && (
                          <p className="text-sm text-muted-foreground mb-3 line-clamp-2">
                            {band.description}
                          </p>
                        )}
                        
                        {band.music_styles && band.music_styles.length > 0 && (
                          <div className="flex flex-wrap gap-1 mb-3 justify-center">
                            {band.music_styles.slice(0, 3).map((style) => (
                              <span key={`${band.id}-style-${style}`} className="px-2 py-1 bg-primary/20 text-primary text-xs rounded-full">
                                {style}
                              </span>
                            ))}
                          </div>
                        )}
                        
                        {band.last_played && (
                          <p className="text-xs text-muted-foreground mb-3">
                            Dernier concert : {new Date(band.last_played).toLocaleDateString('fr-FR')}
                          </p>
                        )}
                        
                        {/* Social Links */}
                        <div className="flex gap-2 mt-2">
                          {band.facebook && (
                            <a href={band.facebook} target="_blank" rel="noopener noreferrer" className="p-2 rounded-full bg-blue-500/20 hover:bg-blue-500/30 transition-colors">
                              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>
                            </a>
                          )}
                          {band.instagram && (
                            <a href={band.instagram} target="_blank" rel="noopener noreferrer" className="p-2 rounded-full bg-pink-500/20 hover:bg-pink-500/30 transition-colors">
                              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163c0-3.403-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44c.795 0 1.439-.645 1.439-1.44s-.644-1.44-1.439-1.44z"/></svg>
                            </a>
                          )}
                          {band.youtube && (
                            <a href={band.youtube} target="_blank" rel="noopener noreferrer" className="p-2 rounded-full bg-red-500/20 hover:bg-red-500/30 transition-colors">
                              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg>
                            </a>
                          )}
                          {band.website && (
                            <a href={band.website} target="_blank" rel="noopener noreferrer" className="p-2 rounded-full bg-green-500/20 hover:bg-green-500/30 transition-colors">
                              <Globe className="w-4 h-4" />
                            </a>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </TabsContent>

          {/* Reviews Tab */}
          <TabsContent value="reviews">
            <div className="space-y-6">
              {/* Average Rating Summary */}
              {totalReviews > 0 && (
                <div className="glassmorphism rounded-2xl p-6 text-center">
                  <div className="flex flex-col items-center gap-2">
                    <StarRating rating={averageRating} size="w-8 h-8" showNumber={false} />
                    <p className="text-4xl font-bold">{averageRating.toFixed(1)}</p>
                    <p className="text-muted-foreground">{totalReviews} avis</p>
                  </div>
                </div>
              )}

              {/* Add Review Button */}
              {user?.role === "musician" && (
                <Dialog open={showReviewDialog} onOpenChange={setShowReviewDialog}>
                  <DialogTrigger asChild>
                    <Button className="w-full bg-primary hover:bg-primary/90 rounded-full gap-2">
                      <Send className="w-4 h-4" />
                      Laisser un avis
                    </Button>
                  </DialogTrigger>
                  <DialogContent className="glassmorphism border-white/10 max-w-md">
                    <DialogHeader>
                      <DialogTitle>Laisser un avis pour {venue?.name}</DialogTitle>
                    </DialogHeader>
                    <div className="space-y-4 mt-4">
                      <div className="space-y-2">
                        <Label>Votre note</Label>
                        <div className="flex justify-center">
                          <StarRatingInput
                            rating={reviewForm.rating}
                            onRatingChange={(rating) => setReviewForm({ ...reviewForm, rating })}
                          />
                        </div>
                      </div>
                      <div className="space-y-2">
                        <Label>Commentaire (optionnel)</Label>
                        <Textarea
                          value={reviewForm.comment}
                          onChange={(e) => setReviewForm({ ...reviewForm, comment: e.target.value })}
                          placeholder="Partagez votre expérience..."
                          className="bg-black/20 border-white/10"
                          rows={4}
                        />
                      </div>
                      <Button
                        onClick={submitReview}
                        disabled={submittingReview}
                        className="w-full bg-primary hover:bg-primary/90 rounded-full"
                      >
                        {submittingReview ? (
                          <>
                            <Loader2 className="w-4 h-4 animate-spin mr-2" />
                            Publication...
                          </>
                        ) : (
                          "Publier l'avis"
                        )}
                      </Button>
                    </div>
                  </DialogContent>
                </Dialog>
              )}

              {/* Reviews List */}
              {reviews.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground glassmorphism rounded-2xl">
                  <Music className="w-12 h-12 mx-auto mb-4 opacity-50" />
                  <p>Aucun avis pour le moment</p>
                  <p className="text-sm mt-2">Soyez le premier à partager votre expérience !</p>
                </div>
              ) : (
                <div className="space-y-4">
                  {reviews.map((review) => (
                    <div key={review.id} className="glassmorphism rounded-xl p-5">
                      <div className="flex items-start justify-between mb-3">
                        <div className="flex items-center gap-3">
                          {review.musician_image ? (
                            <LazyImage 
                              src={review.musician_image} 
                              alt={review.musician_name} 
                              className="w-10 h-10 rounded-full object-cover" 
                            />
                          ) : (
                            <div className="w-10 h-10 rounded-full bg-primary/20 flex items-center justify-center">
                              <User className="w-5 h-5 text-primary" />
                            </div>
                          )}
                          <div>
                            <p className="font-semibold">{review.musician_name}</p>
                            <StarRating rating={review.rating} size="w-4 h-4" showNumber={false} />
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-muted-foreground">
                            {new Date(review.created_at).toLocaleDateString('fr-FR')}
                          </span>
                          {user && user.id === review.musician_user_id ? (
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => deleteReview(review.id)}
                              className="text-muted-foreground hover:text-destructive"
                              title="Supprimer mon avis"
                            >
                              🗑️
                            </Button>
                          ) : user && user.id !== review.musician_user_id ? (
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => reportReview(review.id)}
                              className="text-muted-foreground hover:text-destructive"
                            >
                              <AlertCircle className="w-4 h-4" />
                            </Button>
                          ) : null}
                        </div>
                      </div>

                      {review.comment && (
                        <p className="text-muted-foreground mb-3">{review.comment}</p>
                      )}

                      {review.venue_response && (
                        <div className="mt-4 pl-4 border-l-2 border-primary/30">
                          <p className="text-sm font-semibold text-primary mb-1">
                            Réponse de l&apos;établissement
                          </p>
                          <p className="text-sm text-muted-foreground">{review.venue_response}</p>
                          <p className="text-xs text-muted-foreground mt-1">
                            {new Date(review.venue_response_date).toLocaleDateString('fr-FR')}
                          </p>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </TabsContent>

          {/* Gallery Tab */}
          <TabsContent value="gallery">
            <div className="space-y-6">
              {!venue?.gallery || venue.gallery.length === 0 ? (
                <div className="text-center py-12 text-muted-foreground glassmorphism rounded-2xl">
                  <Music className="w-12 h-12 mx-auto mb-4 opacity-50" />
                  <p>Aucune photo disponible</p>
                </div>
              ) : (
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
                  {sortByTag(venue.gallery, venue.gallery_tags).map((photo, index) => {
                    const label = tagLabel(tagOf(venue.gallery_tags, photo));
                    return (
                    <div key={photo} className="group cursor-pointer relative overflow-hidden rounded-xl" data-testid={`venue-gallery-photo-${index}`}>
                      <LazyImage 
                        src={photo} 
                        alt={label ? `${venue.name} - ${label}` : `${venue.name} - Photo ${index + 1}`}
                        className="w-full h-64 object-cover rounded-xl transition-transform group-hover:scale-105"
                        onClick={() => window.open(photo, '_blank')}
                      />
                      {label && (
                        <span className="absolute top-3 left-3 px-3 py-1 rounded-full bg-black/70 backdrop-blur text-xs text-white pointer-events-none"
                          data-testid={`venue-gallery-tag-${index}`}>{label}</span>
                      )}
                    </div>
                    );
                  })}
                </div>
              )}
            </div>
          </TabsContent>
        </Tabs>
      </main>
      
      {/* Report Dialog */}
      {venue && (
        <ReportProfileDialog
          isOpen={showReportDialog}
          onClose={() => setShowReportDialog(false)}
          reportedUserId={venue.user_id}
          reportedProfileType="venue"
          reportedProfileName={venue.name}
          token={token}
        />
      )}

      {/* Build 95.2 — Interstitiel publicitaire avant Postuler (musiciens free uniquement) */}
      <AdInterstitial
        open={showAdInterstitial}
        onClose={() => setShowAdInterstitial(false)}
        onContinue={() => {
          setShowAdInterstitial(false);
          setShowApplyDialog(true);
        }}
        countdown={5}
      />
    </div>
  );
}
