import { GusoAdminProfile } from '../../components/guso/GusoAdminProfile';
import { Button } from "../../components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "../../components/ui/dialog";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../../components/ui/tabs";
import { MapPin, User, Lock, Pencil } from "lucide-react";
import LazyImage from "../../components/LazyImage";
import { useEffect, useRef, useState } from "react";

// Profile tabs components
import InfoTab from "./profile/InfoTab";
import StylesTab from "./profile/StylesTab";
// SoloTab retiré (Build 90 — projets Solo désormais gérés via SoloProjectFormDialog/BandTab unifié)
// import SoloTab from "./profile/SoloTab";
import BandTab from "./profile/BandTab";
import ConcertsTab from "./profile/ConcertsTab";
import SettingsTab from "./profile/SettingsTab";
import { ShareBandModal, JoinBandModal } from "./profile/BandInviteModals";

const BAND_TYPES = [
  "Duo acoustique",
  "Trio acoustique",
  "Quatuor acoustique",
  "Duo electro acoustique",
  "Trio electro acoustique",
  "Quatuor électro acoustique",
  "Groupe de reprise",
  "Groupe tribute",
  "Groupe de compos",
  "Autre"
];

const REPERTOIRE_TYPES = ["Compos", "Reprises", "Compos + Reprises"];

const SHOW_DURATIONS = [
  "30mn", "45mn", "1h", "1h15", "1h30", "1h45", 
  "2h", "2h15", "2h30", "2h45", 
  "3h", "3h15", "3h30", "3h45", 
  "4h", "4h15", "4h30", "4h45", 
  "5h", "5h15", "5h30", "5h45", "6h"
];

export default function ProfileEditModal({
  open,
  onOpenChange,
  profile,
  profileForm,
  setProfileForm,
  soloProfile,
  setSoloProfile,
  passwordForm,
  setPasswordForm,
  changingPassword,
  token,
  geoPosition,
  logout,
  addToList,
  removeFromList,
  handleSaveProfile,
  handleChangePassword,
  handleOpenBandDialog,
  handleOpenSoloDialog,
  handleDeleteBand,
  handleLeaveBand,
  onViewBandPlanning,
  addConcert,
  removeConcert,
  setNewConcert,
  newConcert,
  API,
  onProfileRefresh
}) {
  const [shareBandModal, setShareBandModal] = useState({ open: false, band: null });
  const [joinBandModal, setJoinBandModal] = useState(false);
  const [isEditing, setIsEditing] = useState(false);
  const [saving, setSaving] = useState(false);

  const save = async () => {
    if (saving) return;
    setSaving(true);
    try { if (await handleSaveProfile()) setIsEditing(false); } finally { setSaving(false); }
  };
  const snapshot = useRef(null);

  useEffect(() => { if (open) setIsEditing(false); }, [open]);

  const startEditing = () => {
    snapshot.current = profileForm;
    setIsEditing(true);
  };

  const cancelEditing = () => {
    // Build 320f — les groupes sont enregistrés immédiatement (onglet Projets) : Annuler ne les retire pas
    if (snapshot.current) setProfileForm({ ...snapshot.current, bands: profileForm.bands });
    setIsEditing(false);
  };

  const handleOpenChange = (next) => {
    if (!next && isEditing) cancelEditing();
    onOpenChange(next);
  };

  const handleShareBand = (band) => {
    setShareBandModal({ open: true, band });
  };

  const handleJoinBand = () => {
    setJoinBandModal(true);
  };

  const handleJoinBandSuccess = () => {
    // Rafraîchir le profil pour afficher le nouveau groupe
    if (onProfileRefresh) {
      onProfileRefresh();
    }
  };

  return (
    <>
      <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>
        <Button variant="ghost" className="gap-2" data-testid="profile-btn">
          {profile?.profile_image ? (
            <LazyImage 
              src={profile.profile_image} 
              alt={profile.pseudo} 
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
          <DialogTitle className="font-heading">Mon Profil Musicien</DialogTitle>
        </DialogHeader>
        
        <Tabs defaultValue="info" className="mt-4">
          <TabsList className="flex w-full overflow-x-auto bg-muted/50 rounded-full p-1 gap-1 scrollbar-thin scrollbar-thumb-cyan-500/50 scrollbar-track-transparent scroll-smooth snap-x snap-mandatory">
            <TabsTrigger value="info" className="rounded-full whitespace-nowrap flex-shrink-0 px-3 sm:px-4 text-xs sm:text-sm snap-center min-w-[70px] sm:min-w-auto">Infos</TabsTrigger>
            <TabsTrigger value="styles" className="rounded-full whitespace-nowrap flex-shrink-0 px-3 sm:px-4 text-xs sm:text-sm snap-center min-w-[70px] sm:min-w-auto">Styles</TabsTrigger>
            <TabsTrigger value="band" className="rounded-full whitespace-nowrap flex-shrink-0 px-3 sm:px-4 text-xs sm:text-sm snap-center min-w-[80px] sm:min-w-auto">Projets</TabsTrigger>
            <TabsTrigger value="concerts" className="rounded-full whitespace-nowrap flex-shrink-0 px-3 sm:px-4 text-xs sm:text-sm snap-center min-w-[80px] sm:min-w-auto">Concerts</TabsTrigger>
            <TabsTrigger value="settings" className="rounded-full whitespace-nowrap flex-shrink-0 px-2 sm:px-4 text-xs sm:text-sm snap-center min-w-[90px] sm:min-w-auto">Paramètres</TabsTrigger>
          </TabsList>

          <TabsContent value="info" className="space-y-4 mt-4">
            <fieldset disabled={!isEditing} className="min-w-0" data-testid="profile-fieldset-infotab">
            <InfoTab
              profile={profile}
              profileForm={profileForm}
              setProfileForm={setProfileForm}
              token={token}
              addToList={addToList}
              removeFromList={removeFromList}
            />
            </fieldset>
            <GusoAdminProfile />
          </TabsContent>

          {/* Onglet Styles musicaux */}
          <TabsContent value="styles" className="space-y-4 mt-4">
            <fieldset disabled={!isEditing} className="min-w-0" data-testid="profile-fieldset-stylestab">
            <StylesTab
              profileForm={profileForm}
              setProfileForm={setProfileForm}
              addToList={addToList}
              removeFromList={removeFromList}
            />
            </fieldset>
          </TabsContent>

          {/* Onglet Solo legacy retiré (Build 90) — projets Solo désormais dans l'onglet "Projets" */}

          {/* Onglet Projets (Solo + Groupes unifiés) */}
          <TabsContent value="band" className="space-y-4 mt-4">
            <BandTab
              profileForm={profileForm}
              handleOpenBandDialog={handleOpenBandDialog}
              handleOpenSoloDialog={handleOpenSoloDialog}
              handleDeleteBand={handleDeleteBand}
              handleLeaveBand={handleLeaveBand}
              onViewPlanning={onViewBandPlanning}
              onShareBand={handleShareBand}
              onJoinBand={handleJoinBand}
              currentUserId={profile?.user_id}
            />
          </TabsContent>

          {/* Onglet Concerts - Placeholder */}
          <TabsContent value="concerts" className="space-y-4 mt-4">
            <fieldset disabled={!isEditing} className="min-w-0" data-testid="profile-fieldset-concertstab">
            <ConcertsTab
              profileForm={profileForm}
              setProfileForm={setProfileForm}
            />
            </fieldset>
          </TabsContent>

          {/* Onglet Paramètres */}
          <TabsContent value="settings" className="space-y-4 mt-4">
            <SettingsTab
              passwordForm={passwordForm}
              setPasswordForm={setPasswordForm}
              handleChangePassword={handleChangePassword}
            />
          </TabsContent>
        </Tabs>

        {isEditing ? (
          <div className="flex gap-3 mt-4">
            <Button variant="outline" onClick={cancelEditing} className="flex-1 rounded-full border-white/20" data-testid="cancel-profile-edit-btn">
              Annuler
            </Button>
            <Button onClick={save} disabled={saving} className="flex-1 bg-primary hover:bg-primary/90 rounded-full" data-testid="save-profile-btn">
              {saving ? "Sauvegarde…" : "Sauvegarder"}
            </Button>
          </div>
        ) : (
          <div className="mt-4 space-y-2">
            <p className="flex items-center justify-center gap-2 text-xs text-muted-foreground" data-testid="profile-locked-hint">
              <Lock className="w-3 h-3" /> Profil verrouillé — appuyez sur « Modifier » pour le changer
            </p>
            <Button onClick={startEditing} className="w-full bg-primary hover:bg-primary/90 rounded-full gap-2" data-testid="edit-profile-btn">
              <Pencil className="w-4 h-4" /> Modifier
            </Button>
          </div>
        )}
      </DialogContent>
    </Dialog>

    {/* Modals pour les codes d'invitation */}
    <ShareBandModal
      open={shareBandModal.open}
      onClose={() => setShareBandModal({ open: false, band: null })}
      band={shareBandModal.band}
      token={token}
    />

    <JoinBandModal
      open={joinBandModal}
      onClose={() => setJoinBandModal(false)}
      token={token}
      onSuccess={handleJoinBandSuccess}
    />
  </>
  );
}
