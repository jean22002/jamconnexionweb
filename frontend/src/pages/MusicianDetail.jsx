import { useState, useEffect, useCallback } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import axios from "axios";
import { Button } from "../components/ui/button";
import { 
  Music, ArrowLeft, Loader2, User, Guitar, MapPin, Calendar,
  Globe, Instagram, Facebook, Youtube, UserPlus, Users, Flag
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useBadgeAutoCheck } from "../hooks/useBadgeAutoCheck";
import { toast } from "sonner";
import LazyImage from "../components/LazyImage";
import UserBadges from "../components/UserBadges";
import ReportProfileDialog from "../components/ReportProfileDialog";
import ProBadge, { getBadgeType } from "../components/ProBadge";
import { buildImageUrl } from "../utils/urlBuilder";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function MusicianDetail() {
  const { id } = useParams();
  const { user, token } = useAuth();
  const { triggerBadgeCheck } = useBadgeAutoCheck();
  const navigate = useNavigate();
  const [musician, setMusician] = useState(null);
  const [loading, setLoading] = useState(true);
  const [participation, setParticipation] = useState(null);
  const [showReportDialog, setShowReportDialog] = useState(false);

  const fetchMusician = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/musicians/${id}`);
      
      // Transform image URLs using buildImageUrl
      const musicianData = {
        ...response.data,
        profile_image: buildImageUrl(response.data.profile_image),
        cover_image: buildImageUrl(response.data.cover_image)
      };
      
      setMusician(musicianData);
      
      // Check if this musician has an active participation
      // We need to fetch from user-specific endpoint if viewing own profile
      // Otherwise check if they have a participation visible publicly
      try {
        // Try to fetch musician's user participation (works for any musician)
        const participationRes = await axios.get(`${API}/musicians/${id}/current-participation`);
        setParticipation(participationRes.data);
      } catch (err) {
        // No active participation
        setParticipation(null);
      }
    } catch (error) {
      console.error("Error:", error);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchMusician();
  }, [fetchMusician]);

  // Build 320e — état réel de la relation : none | sent | received | friends
  const [friendState, setFriendState] = useState({ status: "none" });
  useEffect(() => {
    if (!token || !musician?.user_id || user?.role !== "musician") return;
    const h = { headers: { Authorization: `Bearer ${token}` } };
    Promise.all([
      axios.get(`${API}/friends`, h).catch(() => ({ data: [] })),
      axios.get(`${API}/friends/sent`, h).catch(() => ({ data: [] })),
      axios.get(`${API}/friends/requests`, h).catch(() => ({ data: [] })),
    ]).then(([f, sent, rec]) => {
      const uid = musician.user_id;
      if ((f.data || []).some((x) => x.user_id === uid || x.friend_id === uid)) return setFriendState({ status: "friends" });
      const s = (sent.data || []).find((x) => x.to_user_id === uid);
      if (s) return setFriendState({ status: "sent", id: s.id });
      const r = (rec.data || []).find((x) => x.from_user_id === uid);
      if (r) return setFriendState({ status: "received", id: r.id });
      setFriendState({ status: "none" });
    });
  }, [token, musician?.user_id, user?.role]);

  const acceptFriend = async () => {
    try {
      await axios.post(`${API}/friends/accept/${friendState.id}`, {}, { headers: { Authorization: `Bearer ${token}` } });
      setFriendState({ status: "friends" });
      toast.success("Vous êtes maintenant amis !");
    } catch (error) {
      toast.error(error.response?.data?.detail || "Erreur");
    }
  };

  const sendFriendRequest = async () => {
    if (!token) {
      toast.error("Connectez-vous pour ajouter en ami");
      return;
    }
    try {
      const r = await axios.post(`${API}/friends/request`, { to_user_id: musician.user_id }, { headers: { Authorization: `Bearer ${token}` } });
      setFriendState({ status: "sent", id: r.data?.id });
      toast.success("Demande envoyée!");
      
      // ⭐ Check for new badges after friend request
      triggerBadgeCheck();
    } catch (error) {
      toast.error(error.response?.data?.detail || "Erreur");
    }
  };

  if (loading) {
    return <div className="min-h-screen bg-background flex items-center justify-center"><Loader2 className="w-8 h-8 animate-spin text-primary" /></div>;
  }

  if (!musician) {
    return (
      <div className="min-h-screen bg-background flex flex-col items-center justify-center gap-4">
        <User className="w-16 h-16 text-muted-foreground" />
        <p className="text-muted-foreground">Musicien non trouvé</p>
        <Link to="/"><Button className="bg-primary hover:bg-primary/90 rounded-full">Retour</Button></Link>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background" data-testid="musician-detail">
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

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <button 
          onClick={() => navigate(-1)}
          className="inline-flex items-center gap-2 text-muted-foreground hover:text-white transition-colors mb-6 cursor-pointer bg-transparent border-none"
        >
          <ArrowLeft className="w-4 h-4" /> Retour
        </button>

        {/* Profile Header */}
        <div className="glassmorphism rounded-3xl p-8 mb-8">
          <div className="flex flex-col md:flex-row items-center md:items-start gap-6">
            {musician.profile_image ? (
              <LazyImage 
                src={musician.profile_image} 
                alt={musician.pseudo || "Musicien"} 
                className="w-32 h-32 rounded-full object-cover neon-border" 
              />
            ) : (
              <div className="w-32 h-32 rounded-full bg-primary/20 flex items-center justify-center neon-border">
                <User className="w-16 h-16 text-primary" />
              </div>
            )}
            
            <div className="flex-1 text-center md:text-left">
              <div className="flex items-center justify-center md:justify-start gap-3 mb-2 flex-wrap">
                <h1 className="font-heading font-bold text-3xl">{musician.pseudo}</h1>
                {getBadgeType(musician) && (
                  <ProBadge variant="default" type={getBadgeType(musician)} />
                )}
                {/* Badge Projet Solo */}
                {musician.solo_profile?.has_solo && (
                  <span className="inline-flex items-center gap-1.5 px-3 py-1 bg-gradient-to-r from-purple-500/20 to-pink-500/20 border border-purple-500/30 text-purple-300 text-sm rounded-full font-medium">
                    🎸 Projet Solo
                  </span>
                )}
                {/* Badge GUSO déclaré — Build 152 : signalé aux venues pour déclarations GUSO */}
                {musician.guso_number && (
                  <span
                    data-testid="guso-declared-badge"
                    title="Ce musicien PRO a renseigné son numéro GUSO, prêt à être déclaré par l'établissement."
                    className="inline-flex items-center gap-1.5 px-3 py-1 bg-gradient-to-r from-emerald-500/20 to-teal-500/20 border border-emerald-500/40 text-emerald-300 text-sm rounded-full font-medium"
                  >
                    🎫 GUSO déclaré <span className="text-emerald-400 font-bold">✓</span>
                  </span>
                )}
              </div>
              
              {/* Nom du projet solo */}
              {musician.solo_profile?.has_solo && musician.solo_profile?.solo_project_name && (
                <p className="text-lg text-purple-300 font-semibold mb-2">
                  "{musician.solo_profile.solo_project_name}"
                </p>
              )}
              
              {musician.age && <p className="text-muted-foreground">{musician.age} ans</p>}
              
              <div className="flex flex-wrap justify-center md:justify-start gap-4 mt-4">
                {musician.city && (
                  <div className="flex items-center gap-2 text-muted-foreground">
                    <MapPin className="w-4 h-4" /><span>{musician.city}</span>
                  </div>
                )}
                {musician.experience_years > 0 && (
                  <div className="flex items-center gap-2 text-muted-foreground">
                    <Calendar className="w-4 h-4" /><span>{musician.experience_years} ans d'expérience</span>
                  </div>
                )}
                <div className="flex items-center gap-2 text-muted-foreground">
                  <Users className="w-4 h-4" /><span>{musician.friends_count} ami(s)</span>
                </div>
              </div>
              
              <div className="flex flex-wrap justify-center md:justify-start gap-3 mt-4">
                {musician.facebook && <a href={musician.facebook} target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-white"><Facebook className="w-5 h-5" /></a>}
                {musician.instagram && <a href={`https://instagram.com/${musician.instagram.replace('@', '')}`} target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-white"><Instagram className="w-5 h-5" /></a>}
                {musician.youtube && <a href={musician.youtube} target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-white"><Youtube className="w-5 h-5" /></a>}
                {musician.website && <a href={musician.website} target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-white"><Globe className="w-5 h-5" /></a>}
              </div>
            </div>
            
            <div className="flex gap-3">
              {user?.role === "musician" && user?.id !== musician.user_id && (
                friendState.status === "friends" ? (
                  <Button disabled variant="outline" className="rounded-full gap-2 border-white/20" data-testid="friend-status-friends">
                    <UserPlus className="w-4 h-4" /> Ami ✓
                  </Button>
                ) : friendState.status === "sent" ? (
                  <Button disabled variant="outline" className="rounded-full gap-2 border-white/20" data-testid="friend-status-sent">
                    <UserPlus className="w-4 h-4" /> Demande envoyée
                  </Button>
                ) : friendState.status === "received" ? (
                  <Button onClick={acceptFriend} className="bg-primary hover:bg-primary/90 rounded-full gap-2" data-testid="friend-accept-btn">
                    <UserPlus className="w-4 h-4" /> Accepter la demande
                  </Button>
                ) : (
                  <Button onClick={sendFriendRequest} className="bg-primary hover:bg-primary/90 rounded-full gap-2" data-testid="friend-add-btn">
                    <UserPlus className="w-4 h-4" /> Ajouter
                  </Button>
                )
              )}
              
              {user && user.id !== musician.user_id && token && (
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
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          {/* Bio & Instruments */}
          <div className="space-y-6">
            {/* Badges Section */}
            {token && (
              <div className="glassmorphism rounded-2xl p-6">
                <UserBadges userId={musician.user_id} token={token} limit={6} />
              </div>
            )}
            
            {musician.bio && (
              <div className="glassmorphism rounded-2xl p-6">
                <h2 className="font-heading font-semibold text-lg mb-4">Bio</h2>
                <p className="text-muted-foreground leading-relaxed">{musician.bio}</p>
              </div>
            )}

            {musician.instruments?.length > 0 && (
              <div className="glassmorphism rounded-2xl p-6">
                <h2 className="font-heading font-semibold text-lg mb-4 flex items-center gap-2">
                  <Guitar className="w-5 h-5 text-primary" /> Instruments
                </h2>
                <div className="flex flex-wrap gap-2">
                  {musician.instruments.map((inst, i) => (
                    <span key={i} className="px-4 py-2 bg-primary/20 text-primary rounded-full">{inst}</span>
                  ))}
                </div>
              </div>
            )}

            {musician.music_styles?.length > 0 && (
              <div className="glassmorphism rounded-2xl p-6">
                <h2 className="font-heading font-semibold text-lg mb-4">Styles musicaux</h2>
                <div className="flex flex-wrap gap-2">
                  {musician.music_styles.map((style, i) => (
                    <span key={i} className="px-4 py-2 bg-secondary/20 text-secondary rounded-full">{style}</span>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Band & Concerts */}
          <div className="space-y-6">
            {musician.has_band && musician.band?.name && (
              <div className="glassmorphism rounded-2xl p-6 neon-border">
                <h2 className="font-heading font-semibold text-lg mb-4">Mon Groupe</h2>
                <div className="flex items-center gap-4">
                  {musician.band.photo ? (
                    <LazyImage 
                      src={musician.band.photo} 
                      alt={musician.band.name} 
                      className="w-20 h-20 rounded-xl object-cover" 
                    />
                  ) : (
                    <div className="w-20 h-20 rounded-xl bg-primary/20 flex items-center justify-center">
                      <Music className="w-10 h-10 text-primary" />
                    </div>
                  )}
                  <div>
                    <h3 className="font-heading font-semibold text-xl">{musician.band.name}</h3>
                    <div className="flex gap-3 mt-2">
                      {musician.band.facebook && <a href={musician.band.facebook} target="_blank" rel="noopener noreferrer"><Facebook className="w-4 h-4 text-blue-500" /></a>}
                      {musician.band.instagram && <a href={musician.band.instagram} target="_blank" rel="noopener noreferrer"><Instagram className="w-4 h-4 text-pink-500" /></a>}
                      {musician.band.youtube && <a href={musician.band.youtube} target="_blank" rel="noopener noreferrer"><Youtube className="w-4 h-4 text-red-500" /></a>}
                      {musician.band.website && <a href={musician.band.website} target="_blank" rel="noopener noreferrer"><Globe className="w-4 h-4 text-white" /></a>}
                    </div>
                    {musician.band.bandcamp && (
                      <a href={musician.band.bandcamp} target="_blank" rel="noopener noreferrer" className="text-sm text-secondary hover:underline mt-2 block">
                        Bandcamp
                      </a>
                    )}
                    {musician.band.looking_for_members && (
                      <div className="flex flex-wrap gap-1.5 mt-3" data-testid="public-band-looking-for">
                        <span className="text-xs text-muted-foreground mr-1">Cherche :</span>
                        {(musician.band.looking_for_profiles || []).length > 0
                          ? musician.band.looking_for_profiles.map((p, i) => <span key={i} className="px-2 py-0.5 bg-orange-500/20 text-orange-300 rounded-full text-xs">🎯 {p}</span>)
                          : <span className="text-xs">tous profils</span>}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {musician.concerts?.length > 0 && (() => {
              // Build 320f — séparation à venir / passés, tri par date, date en français
              const today = new Date().toISOString().slice(0, 10);
              const list = musician.concerts.filter(Boolean).map((c) => (typeof c === "string" ? { description: c, date: "" } : c));
              const upcoming = list.filter((c) => (c.date || "") >= today).sort((a, b) => (a.date || "").localeCompare(b.date || ""));
              const past = list.filter((c) => (c.date || "") < today).sort((a, b) => (b.date || "").localeCompare(a.date || ""));
              const fmt = (d) => { const x = d && new Date(`${d}T12:00:00`); return x && !isNaN(x) ? x.toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long", year: "numeric" }) : d; };
              const block = (title, items, tid) => items.length > 0 && (
                <div className="glassmorphism rounded-2xl p-6" data-testid={tid}>
                  <h2 className="font-heading font-semibold text-lg mb-4 flex items-center gap-2">
                    <Calendar className="w-5 h-5 text-primary" /> {title}
                  </h2>
                  <div className="space-y-3">
                    {items.map((concert, i) => (
                      <div key={concert.id || i} className="p-3 bg-muted/30 rounded-lg">
                        <p className="font-medium capitalize">{fmt(concert.date)}{concert.start_time && ` · ${concert.start_time}`}</p>
                        {(concert.venue_name || concert.city) && <p className="text-sm text-muted-foreground">{concert.venue_name || "Lieu TBA"}{concert.city && ` - ${concert.city}`}</p>}
                        {concert.description && <p className="text-xs text-muted-foreground mt-1">{concert.description}</p>}
                      </div>
                    ))}
                  </div>
                </div>
              );
              return (<>{block("Concerts à venir", upcoming, "public-upcoming-concerts")}{block("Concerts passés / Références", past, "public-past-concerts")}</>);
            })()}
          </div>
        </div>
      </main>
      
      {/* Report Dialog */}
      {musician && (
        <ReportProfileDialog
          isOpen={showReportDialog}
          onClose={() => setShowReportDialog(false)}
          reportedUserId={musician.user_id}
          reportedProfileType="musician"
          reportedProfileName={musician.pseudo}
          token={token}
        />
      )}
    </div>
  );
}
