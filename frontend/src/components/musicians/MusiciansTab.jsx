import { enrichWithLocation } from "../../data/city-to-location";
import { useState, useMemo } from "react";
import { Link } from "react-router-dom";
import { Button } from "../ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../ui/tabs";
import { Input } from "../ui/input";
import { MapPin, ArrowLeft, MapPinOff, User, Check, Clock, X, UserPlus, Eye, Search } from "lucide-react";
import LazyImage from "../LazyImage";
import ProBadge, { getBadgeType } from "../ProBadge";
import { REGIONS_FRANCE, DEPARTEMENTS_FRANCE } from "../../data/france-locations";

function MusicianCard({ musician, onSendFriendRequest, onCancelRequest, sentRequests, friends }) {
  // Vérifier si une demande a déjà été envoyée à ce musicien
  const requestSent = sentRequests?.some(req => req.to_user_id === musician.user_id);
  // Trouver l'ID de la demande pour pouvoir l'annuler
  const sentRequest = sentRequests?.find(req => req.to_user_id === musician.user_id);
  // Vérifier si déjà ami (cherche dans user_id ET friend_id pour compatibilité)
  const isFriend = friends?.some(f => 
    f.friend_id === musician.user_id || f.user_id === musician.user_id
  );

  return (
    <div className="card-venue p-5">
      <div className="flex items-start gap-4">
        {musician.profile_image ? (
          <LazyImage 
            src={musician.profile_image} 
            alt={musician.pseudo || "Musicien"} 
            className="w-16 h-16 rounded-full object-cover" 
          />
        ) : (
          <div className="w-16 h-16 rounded-full bg-primary/20 flex items-center justify-center">
            <User className="w-8 h-8 text-primary" />
          </div>
        )}
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1 flex-wrap">
            <h3 className="font-heading font-semibold">{musician.pseudo}</h3>
            {getBadgeType(musician) && (
              <ProBadge variant="compact" type={getBadgeType(musician)} showText={false} />
            )}
            {/* Badge Projet Solo */}
            {musician.solo_profile?.has_solo && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-gradient-to-r from-purple-500/20 to-pink-500/20 border border-purple-500/30 text-purple-300 text-xs rounded-full font-medium">
                🎸 Solo
              </span>
            )}
            {/* Badge GUSO déclaré (Build 152) — signale aux venues les musiciens PRO prêts à être déclarés */}
            {musician.guso_ready && (
              <span
                data-testid="guso-declared-badge-compact"
                title="Musicien PRO déclarable GUSO"
                className="inline-flex items-center gap-1 px-2 py-0.5 bg-gradient-to-r from-emerald-500/20 to-teal-500/20 border border-emerald-500/40 text-emerald-300 text-xs rounded-full font-medium"
              >
                🎫 Déclarable GUSO
              </span>
            )}
          </div>
          {/* Nom du projet solo */}
          {musician.solo_profile?.has_solo && musician.solo_profile?.solo_project_name && (
            <p className="text-sm text-purple-300 font-medium mb-1">
              "{musician.solo_profile.solo_project_name}"
            </p>
          )}
          {musician.city && (
            <p className="text-sm text-muted-foreground flex items-center gap-1">
              <MapPin className="w-3 h-3" />
              {musician.city}
              {musician.department && ` (${musician.department})`}
            </p>
          )}
          {musician.experience_level && (
            <p className="text-xs text-muted-foreground mt-1">
              🎵 {musician.experience_level}
            </p>
          )}
          <div className="flex flex-wrap gap-1 mt-2">
            {musician.instruments?.slice(0, 2).map((inst, i) => (
              <span key={i} className="px-2 py-0.5 bg-primary/20 text-primary text-xs rounded-full">{inst}</span>
            ))}
          </div>
        </div>
      </div>
      <div className="flex gap-2 mt-4">
        {isFriend ? (
          <Button variant="outline" className="flex-1 rounded-full border-green-500/50 text-green-500" disabled>
            <Check className="w-4 h-4 mr-2" /> Ami
          </Button>
        ) : requestSent ? (
          <>
            <Button variant="outline" className="flex-1 rounded-full border-orange-500/50 text-orange-500" disabled>
              <Clock className="w-4 h-4 mr-2" /> Envoyé
            </Button>
            <Button 
              onClick={() => onCancelRequest(sentRequest.id)} 
              variant="outline" 
              size="icon"
              className="rounded-full border-red-500/50 text-red-500 hover:bg-red-500/10"
            >
              <X className="w-4 h-4" />
            </Button>
          </>
        ) : (
          <Button onClick={() => onSendFriendRequest(musician.user_id)} variant="outline" className="flex-1 rounded-full border-white/20 gap-2">
            <UserPlus className="w-4 h-4" /> Ajouter
          </Button>
        )}
        <Link to={`/musician/${musician.id}`} className="flex-1">
          <Button variant="secondary" className="w-full rounded-full gap-2">
            <Eye className="w-4 h-4" /> Voir
          </Button>
        </Link>
      </div>
    </div>
  );
}

const HOST_FILTERS = [
  { key: "jam_host", label: "Animateurs de bœuf", icon: "🎸", testId: "filter-jam-host-toggle" },
  { key: "karaoke_host", label: "Animateurs karaoké", icon: "🎤", testId: "filter-karaoke-host-toggle" },
  { key: "spectacle_host", label: "Artistes de spectacle", icon: "🎭", testId: "filter-spectacle-host-toggle" },
];
const hasHostRole = (m, key) => (m.bands || []).some(b => b?.band_type === "Solo" && b?.[key]);


export default function MusiciansTab({ 
  musicians, 
  currentUserId,
  onSendFriendRequest, 
  onCancelFriendRequest,
  sentRequests,
  friends
}) {
  const [selectedRegion, setSelectedRegion] = useState(null);
  const [selectedDepartment, setSelectedDepartment] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  // Build 152.2 — filtre "GUSO déclaré uniquement" pour les venues qui préparent une déclaration
  const [gusoOnly, setGusoOnly] = useState(false);
  // Filtres cumulables : un musicien s'affiche s'il correspond à AU MOINS un filtre coché
  const [hostFilters, setHostFilters] = useState([]);
  const toggleHost = (k) => setHostFilters(cur => (cur.includes(k) ? cur.filter(x => x !== k) : [...cur, k]));

  // Filtrer le musicien connecté - Optimisé avec useMemo
  const otherMusicians = useMemo(() => 
    musicians.filter(m => m.user_id !== currentUserId).map(enrichWithLocation),
    [musicians, currentUserId]
  );

  // Fonction de recherche + filtre GUSO
  const searchMusicians = useMemo(() => {
    let list = otherMusicians;

    // Filtre GUSO déclaré uniquement (Build 152.2)
    if (gusoOnly || hostFilters.length) {
      list = list.filter(m => (gusoOnly && !!m.guso_ready) || hostFilters.some(k => hasHostRole(m, k)));
    }

    if (!searchQuery.trim()) return list;

    const norm = (t) => (t || "").toString().normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    const query = norm(searchQuery.trim());
    // Recherche limitée au nom du musicien et au nom de ses projets (groupes, solo)
    return list.filter(m => [
      m.pseudo, m.name,
      m.solo_profile?.solo_project_name, m.solo_profile?.solo_name,
      ...(m.bands || []).map(b => b?.name),
    ].some(f => norm(f).includes(query)));
  }, [otherMusicians, searchQuery, gusoOnly, hostFilters]);

  // Compteur toujours calculé sur otherMusicians (avant filtre GUSO) pour label du toggle
  const gusoCount = useMemo(
    () => otherMusicians.filter(m => !!m.guso_ready).length,
    [otherMusicians]
  );

  // Pré-calculer les listes filtrées pour éviter les recalculs dans le JSX
  const franceMusicians = useMemo(() => 
    searchMusicians.filter(m => !m.country || m.country === 'France'),
    [searchMusicians]
  );

  const countryMusicians = useMemo(() => 
    searchMusicians.filter(m => m.country && m.country !== 'France'),
    [searchMusicians]
  );

  return (
    <div className="space-y-6">
      {/* Barre de recherche */}
      <div className="glassmorphism rounded-2xl p-6">
        <h2 className="font-heading font-semibold text-xl mb-4 flex items-center gap-2">
          <Search className="w-5 h-5 text-primary" />
          Rechercher un musicien
        </h2>
        <div className="relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
          <Input
            type="text"
            placeholder="Nom du musicien ou nom du projet..."
            data-testid="musicians-search-input"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="pl-10 bg-black/20 border-white/10 rounded-full"
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-white"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
        {searchQuery && (
          <p className="text-sm text-muted-foreground mt-2">
            {searchMusicians.length} résultat{searchMusicians.length > 1 ? 's' : ''} trouvé{searchMusicians.length > 1 ? 's' : ''}
          </p>
        )}

        {/* Toggle "GUSO déclaré uniquement" — Build 152.2 */}
        <div className="mt-4 flex items-center gap-3 flex-wrap">
          <button
            type="button"
            onClick={() => setGusoOnly(v => !v)}
            data-testid="filter-guso-only-toggle"
            aria-pressed={gusoOnly}
            className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium transition-all border ${
              gusoOnly
                ? "bg-gradient-to-r from-emerald-500/30 to-teal-500/30 border-emerald-500/60 text-emerald-200 shadow-[0_0_20px_rgba(16,185,129,0.25)]"
                : "bg-black/20 border-white/10 text-muted-foreground hover:border-emerald-500/40 hover:text-emerald-300"
            }`}
          >
            <span className="text-base leading-none">🎫</span>
            Musiciens GUSO uniquement
            <span className={`text-xs px-2 py-0.5 rounded-full ${gusoOnly ? "bg-emerald-500/40 text-emerald-100" : "bg-white/10"}`}>
              {gusoCount}
            </span>
            {gusoOnly && <Check className="w-3.5 h-3.5" />}
          </button>
          {HOST_FILTERS.map(f => {
            const active = hostFilters.includes(f.key);
            return (
              <button
                key={f.key}
                type="button"
                onClick={() => toggleHost(f.key)}
                data-testid={f.testId}
                aria-pressed={active}
                className={`inline-flex items-center gap-2 px-4 py-2 rounded-full text-sm font-medium transition-all border ${
                  active
                    ? "bg-amber-500/25 border-amber-500/60 text-amber-200"
                    : "bg-black/20 border-white/10 text-muted-foreground hover:border-amber-500/40 hover:text-amber-300"
                }`}
              >
                <span className="text-base leading-none">{f.icon}</span>
                {f.label}
                <span data-testid={`${f.testId}-count`} className={`text-xs px-2 py-0.5 rounded-full ${active ? "bg-amber-500/40 text-amber-100" : "bg-white/10"}`}>
                  {otherMusicians.filter(m => hasHostRole(m, f.key)).length}
                </span>
                {active && <Check className="w-3.5 h-3.5" />}
              </button>
            );
          })}
        </div>
        {(gusoOnly || hostFilters.length > 0) && (
          <p className="text-xs text-muted-foreground mt-3" data-testid="musicians-filters-summary">
            {searchMusicians.length} musicien{searchMusicians.length > 1 ? 's' : ''} correspondant à au moins un filtre ·{' '}
            <button type="button" className="underline" onClick={() => { setGusoOnly(false); setHostFilters([]); }} data-testid="musicians-filters-reset">Tout afficher</button>
          </p>
        )}
      </div>

      {/* Filtres de localisation */}
      <div className="glassmorphism rounded-2xl p-6">
        <h2 className="font-heading font-semibold text-xl mb-4">Filtrer par localisation</h2>
        
        <Tabs defaultValue="all" className="w-full" onValueChange={() => {
          setSelectedRegion(null);
          setSelectedDepartment(null);
        }}>
          <TabsList className="flex w-full overflow-x-auto bg-muted/50 rounded-full p-1 gap-1 scrollbar-thin scrollbar-thumb-cyan-500/50 scrollbar-track-transparent">
            <TabsTrigger value="all" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">
              Tous ({searchMusicians.length})
            </TabsTrigger>
            <TabsTrigger value="france" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">
              France ({franceMusicians.length})
            </TabsTrigger>
            <TabsTrigger value="region" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">
              Par Région
            </TabsTrigger>
            <TabsTrigger value="department" className="rounded-full whitespace-nowrap flex-shrink-0 px-4">
              Par Département
            </TabsTrigger>
            <TabsTrigger value="country" className="rounded-full">
              Autres Pays
            </TabsTrigger>
          </TabsList>

          {/* Tous les musiciens */}
          <TabsContent value="all" className="mt-6">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {searchMusicians.map((musician) => (
                <MusicianCard 
                  key={musician.id} 
                  musician={musician} 
                  onSendFriendRequest={onSendFriendRequest}
                  onCancelRequest={onCancelFriendRequest}
                  sentRequests={sentRequests}
                  friends={friends}
                />
              ))}
            </div>
          </TabsContent>

          {/* France */}
          <TabsContent value="france" className="mt-6">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {franceMusicians.map((musician) => (
                  <MusicianCard 
                    key={musician.id} 
                    musician={musician} 
                    onSendFriendRequest={onSendFriendRequest}
                    onCancelRequest={onCancelFriendRequest}
                    sentRequests={sentRequests}
                    friends={friends}
                  />
                ))}
            </div>
          </TabsContent>

          {/* Par Région */}
          <TabsContent value="region" className="mt-6">
            {(() => {
              const musiciansByRegion = {};
              REGIONS_FRANCE.forEach(region => {
                musiciansByRegion[region] = [];
              });
              franceMusicians
                .forEach(m => {
                  if (m.region && musiciansByRegion[m.region]) {
                    musiciansByRegion[m.region].push(m);
                  }
                });
              
              if (selectedRegion) {
                return (
                  <div>
                    <Button 
                      onClick={() => setSelectedRegion(null)} 
                      variant="outline" 
                      className="mb-4 rounded-full gap-2"
                    >
                      <ArrowLeft className="w-4 h-4" /> Retour aux régions
                    </Button>
                    <h3 className="font-heading font-semibold text-xl mb-4 flex items-center gap-2">
                      <MapPin className="w-6 h-6 text-primary" />
                      {selectedRegion} ({musiciansByRegion[selectedRegion]?.length || 0} musicien{(musiciansByRegion[selectedRegion]?.length || 0) > 1 ? 's' : ''})
                    </h3>
                    {musiciansByRegion[selectedRegion]?.length > 0 ? (
                      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                        {musiciansByRegion[selectedRegion].map((musician) => (
                          <MusicianCard 
                            key={musician.id} 
                            musician={musician} 
                            onSendFriendRequest={onSendFriendRequest}
                            onCancelRequest={onCancelFriendRequest}
                            sentRequests={sentRequests}
                            friends={friends}
                          />
                        ))}
                      </div>
                    ) : (
                      <div className="text-center py-8 text-muted-foreground">
                        <MapPinOff className="w-12 h-12 mx-auto mb-2 opacity-50" />
                        <p>Aucun musicien dans cette région pour le moment</p>
                      </div>
                    )}
                  </div>
                );
              }
              
              return (
                <div>
                  <h3 className="font-heading font-semibold text-lg mb-4">
                    Toutes les régions de France
                  </h3>
                  <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
                    {REGIONS_FRANCE.map(region => {
                      const count = musiciansByRegion[region]?.length || 0;
                      return (
                        <Button
                          key={region}
                          onClick={() => setSelectedRegion(region)}
                          variant="outline"
                          className={`h-auto py-4 px-4 flex flex-col items-center gap-2 transition-all ${
                            count > 0 
                              ? 'hover:bg-primary/10 hover:border-primary' 
                              : 'opacity-50 hover:bg-muted/10'
                          }`}
                        >
                          <MapPin className={`w-5 h-5 ${count > 0 ? 'text-primary' : 'text-muted-foreground'}`} />
                          <div className="text-center">
                            <div className="font-semibold text-sm">{region}</div>
                            <div className={`text-xs mt-1 ${count > 0 ? 'text-primary font-semibold' : 'text-muted-foreground'}`}>
                              {count} musicien{count > 1 ? 's' : ''}
                            </div>
                          </div>
                        </Button>
                      );
                    })}
                  </div>
                </div>
              );
            })()}
          </TabsContent>

          {/* Par Département */}
          <TabsContent value="department" className="mt-6">
            {(() => {
              const musiciansByDepartment = {};
              DEPARTEMENTS_FRANCE.forEach(dept => {
                musiciansByDepartment[dept.code] = {
                  nom: dept.nom,
                  musicians: []
                };
              });
              franceMusicians
                .forEach(m => {
                  // Build 320b : code (« 34 ») ou nom (« Hérault », profils enregistrés depuis le mobile)
                  const key = musiciansByDepartment[m.department]
                    ? m.department
                    : DEPARTEMENTS_FRANCE.find(d => d.nom.toLowerCase() === String(m.department || '').toLowerCase())?.code;
                  if (key && musiciansByDepartment[key]) {
                    musiciansByDepartment[key].musicians.push(m);
                  }
                });
              
              if (selectedDepartment) {
                const deptData = musiciansByDepartment[selectedDepartment];
                return (
                  <div>
                    <Button 
                      onClick={() => setSelectedDepartment(null)} 
                      variant="outline" 
                      className="mb-4 rounded-full gap-2"
                    >
                      <ArrowLeft className="w-4 h-4" /> Retour aux départements
                    </Button>
                    <h3 className="font-heading font-semibold text-xl mb-4 flex items-center gap-2">
                      <MapPin className="w-6 h-6 text-secondary" />
                      {selectedDepartment} - {deptData?.nom} ({deptData?.musicians.length || 0} musicien{(deptData?.musicians.length || 0) > 1 ? 's' : ''})
                    </h3>
                    {deptData?.musicians.length > 0 ? (
                      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                        {deptData.musicians.map((musician) => (
                          <MusicianCard 
                            key={musician.id} 
                            musician={musician} 
                            onSendFriendRequest={onSendFriendRequest}
                            onCancelRequest={onCancelFriendRequest}
                            sentRequests={sentRequests}
                            friends={friends}
                          />
                        ))}
                      </div>
                    ) : (
                      <div className="text-center py-8 text-muted-foreground">
                        <MapPinOff className="w-12 h-12 mx-auto mb-2 opacity-50" />
                        <p>Aucun musicien dans ce département</p>
                      </div>
                    )}
                  </div>
                );
              }
              
              return (
                <div>
                  <h3 className="font-heading font-semibold text-lg mb-4">
                    Tous les départements de France
                  </h3>
                  <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
                    {DEPARTEMENTS_FRANCE.map(dept => {
                      const count = musiciansByDepartment[dept.code]?.musicians.length || 0;
                      return (
                        <Button
                          key={dept.code}
                          onClick={() => setSelectedDepartment(dept.code)}
                          variant="outline"
                          className={`h-auto py-3 px-3 flex flex-col items-center gap-2 transition-all ${
                            count > 0 
                              ? 'hover:bg-secondary/10 hover:border-secondary' 
                              : 'opacity-50 hover:bg-muted/10'
                          }`}
                        >
                          <div className={`text-lg font-bold ${count > 0 ? 'text-secondary' : 'text-muted-foreground'}`}>
                            {dept.code}
                          </div>
                          <div className="text-center">
                            <div className="font-semibold text-xs leading-tight">{dept.nom}</div>
                            <div className={`text-xs mt-1 ${count > 0 ? 'text-secondary font-semibold' : 'text-muted-foreground'}`}>
                              {count} musicien{count > 1 ? 's' : ''}
                            </div>
                          </div>
                        </Button>
                      );
                    })}
                  </div>
                </div>
              );
            })()}
          </TabsContent>

          {/* Autres Pays */}
          <TabsContent value="country" className="mt-6">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {countryMusicians.map((musician) => (
                  <MusicianCard 
                    key={musician.id} 
                    musician={musician} 
                    onSendFriendRequest={onSendFriendRequest}
                    onCancelRequest={onCancelFriendRequest}
                    sentRequests={sentRequests}
                    friends={friends}
                  />
                ))}
            </div>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
