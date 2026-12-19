import { ArtistSpecialtyFields } from "../../../components/ArtistSpecialtyFields";
import { PhonePublicToggle } from "../../../components/PhonePublicToggle";
import { ArtistTypePicker } from '../../../components/ArtistTypePicker';
import { Label } from "../../../components/ui/label";
import { Input } from "../../../components/ui/input";
import { Textarea } from "../../../components/ui/textarea";
import { MusicianImageUpload } from "../../../components/ui/image-upload";
import { CityAutocomplete } from "../../../components/CityAutocomplete";
import { X, Plus } from "lucide-react";
import { INSTRUMENTS_LIST } from "../../../data/musician-constants";

export default function InfoTab({ 
  profile,
  profileForm, 
  setProfileForm, 
  token,
  addToList,
  removeFromList 
}) {
  const isPro = profile?.is_pro === true;
  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <Label>Photo de profil</Label>
        <MusicianImageUpload
          value={profileForm.profile_image}
          onChange={(url) => {
            console.log('📸 Musician profile image updated:', url);
            setProfileForm(prev => ({ ...prev, profile_image: url }));
          }}
          token={token}
          photoType="profile"
        />
      </div>

      <ArtistTypePicker
        value={profileForm.artist_type || "Musicien"}
        onChange={(v) => setProfileForm({ ...profileForm, artist_type: v })}
        testIdPrefix="profile-artist-type"
      />
      <ArtistSpecialtyFields
        artistType={profileForm.artist_type}
        styles={profileForm.music_styles || []}
        onStyles={(v) => setProfileForm({ ...profileForm, music_styles: v })}
        genres={profileForm.spectacle_genres || []}
        onGenres={(v) => setProfileForm({ ...profileForm, spectacle_genres: v })}
        testIdPrefix="profile"
      />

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
        <Label>Instruments</Label>
        {/* Build 320e — choix dans la liste ; saisie libre conservée pour un instrument absent */}
        <div className="flex flex-wrap gap-2" data-testid="instrument-choices">
          {INSTRUMENTS_LIST.filter((inst) => inst !== "Autre" && !profileForm.instruments.includes(inst)).map((inst) => (
            <button
              key={inst}
              type="button"
              onClick={() => addToList('instruments', inst)}
              className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm border border-white/15 hover:border-primary hover:bg-primary/10 transition-colors disabled:opacity-50"
              data-testid={`instrument-choice-${inst}`}
            >
              <Plus className="w-3 h-3" />{inst}
            </button>
          ))}
        </div>
        <Input 
          placeholder="Autre instrument : tapez puis Entrée" 
          onKeyPress={(e) => { 
            if (e.key === 'Enter') { 
              addToList('instruments', e.target.value); 
              e.target.value = ''; 
            } 
          }} 
          className="bg-black/20 border-white/10" 
        />
        <div className="flex flex-wrap gap-2">
          {profileForm.instruments.map((inst, i) => (
            <span key={i} className="inline-flex items-center gap-1 px-3 py-1 bg-primary/20 rounded-full text-sm">
              {inst}
              <button type="button" onClick={() => removeFromList('instruments', inst)} className="hover:text-red-500" aria-label={`Retirer ${inst}`} data-testid={`remove-instruments-${i}`}>
                <X className="w-3 h-3" />
              </button>
            </span>
          ))}
        </div>
      </div>
      
      <div className="space-y-2">
        <Label>Email</Label>
        <Input 
          type="email" 
          value={profileForm.email} 
          onChange={(e) => setProfileForm({ ...profileForm, email: e.target.value })} 
          className="bg-black/20 border-white/10" 
        />
      </div>
      
      <div className="space-y-2">
        <Label>Téléphone</Label>
        <Input 
          type="tel" 
          value={profileForm.phone} 
          onChange={(e) => setProfileForm({ ...profileForm, phone: e.target.value })} 
          className="bg-black/20 border-white/10" 
        />
      </div>
      <PhonePublicToggle />

      {isPro && (
        <div className="space-y-2" data-testid="guso-number-field">
          <Label className="flex items-center gap-2">
            🎫 Numéro GUSO
            <span className="text-[10px] font-bold bg-gradient-to-r from-cyan-500 to-blue-500 text-white px-2 py-0.5 rounded-full">PRO</span>
          </Label>
          <Input
            type="text"
            inputMode="numeric"
            value={profileForm.guso_number || ""}
            onChange={(e) => setProfileForm({ ...profileForm, guso_number: e.target.value.replace(/[^\d]/g, "").slice(0, 12) })}
            placeholder="12 chiffres — ex : 123456789012"
            maxLength={12}
            className="bg-black/20 border-white/10"
            data-testid="guso-number-input"
          />
          <p className="text-xs text-muted-foreground">
            Utilisé pour les déclarations GUSO automatiques par les établissements.
          </p>
        </div>
      )}
      
      <div className="space-y-2" data-testid="musician-city-field">
        <CityAutocomplete
          value={profileForm.city}
          onSelect={(c) => {
            setProfileForm({
              ...profileForm,
              city: c.city,
              postal_code: c.postalCode,
              department: c.department,
              department_name: c.departmentName,
              region: c.region
            });
          }}
          placeholder="Recherchez votre ville..."
          className="bg-black/20 border-white/10"
        />
      </div>
    </div>
  );
}
