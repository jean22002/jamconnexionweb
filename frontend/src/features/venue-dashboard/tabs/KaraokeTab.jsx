import { PaymentQuickButton } from "../components/PaymentQuickButton";
import { StyleChips } from "../components/StyleChips";
import { Button } from "../../../components/ui/button";
import { TechSheetRequestButton } from "../../../components/TechSheetRequestButton";
import { JamOrganizerField, RepeatWeeklyField, HOST_STATUS } from "./JamOrganizerField";
import { Plus, Edit, Trash2, Calendar, Clock, Mic, Users } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "../../../components/ui/dialog";
import { Label } from "../../../components/ui/label";
import { Input } from "../../../components/ui/input";
import { Textarea } from "../../../components/ui/textarea";
import TimeSelect from "../../../components/TimeSelect";
import { sortEventsUpcomingFirst, isEventPast, pastEventCardClass } from "../../../utils/eventUtils";

export default function KaraokeTab({ 
  karaokes,
  handleOpenKaraokeDialog,
  handleEditEvent,
  handleDeleteEvent,
  // Nouveaux props pour le Dialog
  showKaraokeDialog,
  setShowKaraokeDialog,
  karaokeForm,
  setKaraokeForm,
  handleCreateKaraoke
}) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="font-heading font-semibold text-xl">Karaoké</h2>
        <Dialog open={showKaraokeDialog} onOpenChange={setShowKaraokeDialog}>
          <DialogTrigger asChild>
            <Button className="bg-primary hover:bg-primary/90 rounded-full gap-2">
              <Plus className="w-4 h-4" /> Nouveau karaoké
            </Button>
          </DialogTrigger>
          <DialogContent className="glassmorphism border-white/10 max-w-lg max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Créer une soirée karaoké</DialogTitle>
            </DialogHeader>
            <div className="space-y-4 mt-4">
              <JamOrganizerField form={karaokeForm} setForm={setKaraokeForm} kind="karaoke" />
              <div className="grid grid-cols-3 gap-4">
                <div className="space-y-2">
                  <Label>Date</Label>
                  <Input 
                    type="date" 
                    value={karaokeForm.date} 
                    onChange={(e) => setKaraokeForm({ ...karaokeForm, date: e.target.value })} 
                    className="bg-black/20 border-white/10"
                  />
                </div>
                <div className="space-y-2">
                  <Label>Heure début</Label>
                  <TimeSelect
                    value={karaokeForm.start_time}
                    onChange={(value) => setKaraokeForm({ ...karaokeForm, start_time: value })}
                    placeholder="Heure de début"
                  />
                </div>
                <div className="space-y-2">
                  <Label>Heure fin</Label>
                  <TimeSelect
                    value={karaokeForm.end_time}
                    onChange={(value) => setKaraokeForm({ ...karaokeForm, end_time: value })}
                    placeholder="Heure de fin"
                  />
                </div>
              </div>
              <div className="space-y-2">
                <Label>Titre</Label>
                <Input 
                  value={karaokeForm.title} 
                  onChange={(e) => setKaraokeForm({ ...karaokeForm, title: e.target.value })} 
                  placeholder="Ex: Soirée Karaoké Pop-Rock"
                  className="bg-black/20 border-white/10" 
                />
              </div>
              <div className="space-y-2">
                <Label>Description</Label>
                <Textarea 
                  value={karaokeForm.description} 
                  onChange={(e) => setKaraokeForm({ ...karaokeForm, description: e.target.value })} 
                  placeholder="Décrivez votre soirée karaoké..."
                  className="bg-black/20 border-white/10" 
                  rows={3}
                />
              </div>
              <div className="space-y-2">
                <Label>Styles musicaux (optionnel)</Label>
                <StyleChips value={karaokeForm.music_styles} onChange={(v) => setKaraokeForm({ ...karaokeForm, music_styles: v })} testId="karaoke-style-chips" />
              </div>

              {/* Nouveaux champs : Conditions & Tarif */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Conditions</Label>
                  <Input 
                    value={karaokeForm.conditions} 
                    onChange={(e) => setKaraokeForm({ ...karaokeForm, conditions: e.target.value })} 
                    placeholder="Ex: Animateur, DJ, Matériel fourni"
                    className="bg-black/20 border-white/10" 
                  />
                </div>
                <div className="space-y-2">
                  <Label>Tarif</Label>
                  <Input 
                    value={karaokeForm.price} 
                    onChange={(e) => setKaraokeForm({ ...karaokeForm, price: e.target.value })} 
                    placeholder="Ex: Gratuit, 5€, PAF"
                    className="bg-black/20 border-white/10" 
                  />
                </div>
              </div>

              <RepeatWeeklyField form={karaokeForm} setForm={setKaraokeForm} />
              <Button 
                onClick={handleCreateKaraoke} 
                className="w-full bg-primary hover:bg-primary/90 rounded-full"
              >
                Créer le karaoké
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {karaokes.length === 0 ? (
        <div className="glassmorphism rounded-2xl p-12 text-center">
          <Mic className="w-16 h-16 mx-auto mb-4 opacity-50" />
          <h3 className="text-lg font-semibold mb-2">Aucun karaoké</h3>
          <p className="text-muted-foreground mb-4">Créez votre première soirée karaoké</p>
          <Button 
            onClick={handleOpenKaraokeDialog}
            className="bg-primary hover:bg-primary/90 rounded-full"
          >
            <Plus className="w-4 h-4 mr-2" />
            Nouveau karaoké
          </Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {sortEventsUpcomingFirst(karaokes).map((karaoke) => {
            const past = isEventPast(karaoke);
            return (
            <div key={karaoke.id} className={`glassmorphism rounded-xl p-4 hover:border-pink-500/50 transition-all border-2 border-pink-500/20 ${past ? pastEventCardClass : ''}`}>
              {past && (
                <div className="inline-block mb-2 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-white/10 text-muted-foreground uppercase tracking-wide">
                  Terminé
                </div>
              )}
              <h3 className="font-semibold text-lg mb-2">{karaoke.title || 'Soirée Karaoké'}</h3>
              {karaoke.organizer_type === "external" && karaoke.jam_host_name && (
                <p className="text-sm mb-2 text-amber-300" data-testid={`venue-karaoke-host-external-${karaoke.id}`}>🎤 Animé par <strong>{karaoke.jam_host_name}</strong></p>
              )}
              {karaoke.organizer_type === "host" && karaoke.jam_host_name && (
                <p className="text-sm mb-2 text-amber-300" data-testid={`venue-karaoke-host-${karaoke.id}`}>🎤 Animé par <strong>{karaoke.jam_host_name}</strong>
                  <span className={`block text-xs ${HOST_STATUS[karaoke.jam_host_status || "pending"].cls}`}>{HOST_STATUS[karaoke.jam_host_status || "pending"].label}</span></p>
              )}
              {karaoke.organizer_type === "host" && karaoke.jam_host_status === "accepted" && karaoke.jam_host_musician_id && (
                <div className="mb-2"><TechSheetRequestButton kind="karaoke" eventId={karaoke.id} performerRef={karaoke.jam_host_musician_id} name={karaoke.jam_host_name} /></div>
              )}
              <div className="space-y-1 text-sm text-muted-foreground mb-3">
                <div className="flex items-center gap-2">
                  <Calendar className="w-4 h-4" />
                  <span>{new Date(karaoke.date).toLocaleDateString('fr-FR')}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4" />
                  <span>{karaoke.start_time} - {karaoke.end_time}</span>
                </div>
                <div className="flex items-center gap-2 mt-2">
                  <Users className="w-4 h-4 text-pink-400" />
                  <span className="text-pink-400 font-medium" data-testid={`karaoke-participants-count-${karaoke.id}`}>
                    {karaoke.participants_count || 0} participant{(karaoke.participants_count || 0) > 1 ? 's' : ''}
                  </span>
                </div>
                {karaoke.conditions && (
                  <div className="flex items-center gap-2">
                    <Mic className="w-4 h-4" />
                    <span className="text-xs">{karaoke.conditions}</span>
                  </div>
                )}
                {karaoke.price && (
                  <div className="flex items-center gap-2 mt-2">
                    <span className="text-xs bg-green-500/20 text-green-400 px-2 py-1 rounded-full font-medium">
                      {karaoke.price}
                    </span>
                  </div>
                )}
              </div>
              <div className="flex flex-wrap gap-2">
                <PaymentQuickButton event={karaoke} kind="karaoke" />
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleEditEvent(karaoke, 'karaoke')}
                  className="flex-1 rounded-full"
                >
                  <Edit className="w-3 h-3 mr-1" />
                  Éditer
                </Button>
                <Button
                  variant="destructive"
                  size="sm"
                  onClick={() => handleDeleteEvent(karaoke.id, 'karaoke')}
                  className="rounded-full"
                >
                  <Trash2 className="w-3 h-3" />
                </Button>
              </div>
            </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
