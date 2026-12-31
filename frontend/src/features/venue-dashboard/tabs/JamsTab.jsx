import { PaymentQuickButton } from "../components/PaymentQuickButton";
import { StyleChips } from "../components/StyleChips";
import { InstrumentChips } from "../components/InstrumentChips";
import { Button } from "../../../components/ui/button";
import { TechSheetRequestButton } from "../../../components/TechSheetRequestButton";
import { Plus, Edit, Trash2, Calendar, Clock, Music, Users } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "../../../components/ui/dialog";
import { Label } from "../../../components/ui/label";
import { Input } from "../../../components/ui/input";
import { Textarea } from "../../../components/ui/textarea";
import TimeSelect from "../../../components/TimeSelect";
import { sortEventsUpcomingFirst, isEventPast, pastEventCardClass } from "../../../utils/eventUtils";
import { JamOrganizerField, RepeatWeeklyField, HOST_STATUS } from "./JamOrganizerField";

export default function JamsTab({ 
  jams,
  handleOpenJamDialog,
  handleEditEvent,
  handleDeleteEvent,
  // Nouveaux props pour le Dialog
  showJamDialog,
  setShowJamDialog,
  jamForm,
  setJamForm,
  handleCreateJam
}) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="font-heading font-semibold text-xl">Bœufs Musicaux</h2>
        <Dialog open={showJamDialog} onOpenChange={setShowJamDialog}>
          <DialogTrigger asChild>
            <Button className="bg-primary hover:bg-primary/90 rounded-full gap-2" data-testid="new-jam-btn">
              <Plus className="w-4 h-4" /> Nouveau bœuf
            </Button>
          </DialogTrigger>
          <DialogContent className="glassmorphism border-white/10 max-w-lg max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Créer un bœuf musical</DialogTitle>
            </DialogHeader>
            <div className="space-y-4 mt-4">
              <JamOrganizerField form={jamForm} setForm={setJamForm} />
              <div className="grid grid-cols-3 gap-4">
                <div className="space-y-2">
                  <Label>Date</Label>
                  <Input 
                    type="date" 
                    value={jamForm.date} 
                    onChange={(e) => setJamForm({ ...jamForm, date: e.target.value })} 
                    className="bg-black/20 border-white/10"
                  />
                </div>
                <div className="space-y-2">
                  <Label>Heure début</Label>
                  <TimeSelect
                    value={jamForm.start_time}
                    onChange={(value) => setJamForm({ ...jamForm, start_time: value })}
                    placeholder="Heure de début"
                  />
                </div>
                <div className="space-y-2">
                  <Label>Heure fin</Label>
                  <TimeSelect
                    value={jamForm.end_time}
                    onChange={(value) => setJamForm({ ...jamForm, end_time: value })}
                    placeholder="Heure de fin"
                  />
                </div>
              </div>
              <div className="space-y-2">
                <Label>Styles musicaux</Label>
                <StyleChips value={jamForm.music_styles} onChange={(v) => setJamForm({ ...jamForm, music_styles: v })} testId="jam-style-chips" />
              </div>
              <div className="space-y-2">
                <Label>Instruments / matériel déjà sur place</Label>
                <InstrumentChips value={jamForm.instruments_available || []} onChange={(v) => setJamForm({ ...jamForm, instruments_available: v, has_instruments: v.length > 0 })} testId="jam-instrument-chips" />
              </div>
              <div className="space-y-2">
                <Label>Règles / Informations</Label>
                <Textarea 
                  value={jamForm.rules} 
                  onChange={(e) => setJamForm({ ...jamForm, rules: e.target.value })} 
                  placeholder="Ex: Ouvert à tous, 3 morceaux max par musicien..."
                  className="bg-black/20 border-white/10" 
                  rows={3}
                />
              </div>
              <RepeatWeeklyField form={jamForm} setForm={setJamForm} />
              <Button 
                onClick={handleCreateJam} 
                className="w-full bg-primary hover:bg-primary/90 rounded-full"
              >
                Créer le bœuf
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {jams.length === 0 ? (
        <div className="glassmorphism rounded-2xl p-12 text-center">
          <Music className="w-16 h-16 mx-auto mb-4 opacity-50" />
          <h3 className="text-lg font-semibold mb-2">Aucun bœuf</h3>
          <p className="text-muted-foreground mb-4">Créez votre premier bœuf musical</p>
          <Button 
            onClick={handleOpenJamDialog}
            className="bg-primary hover:bg-primary/90 rounded-full"
          >
            <Plus className="w-4 h-4 mr-2" />
            Nouveau bœuf
          </Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {sortEventsUpcomingFirst(jams).map((jam) => {
            const past = isEventPast(jam);
            return (
            <div key={jam.id} className={`glassmorphism rounded-xl p-4 hover:border-purple-500/50 transition-all border-2 border-purple-500/20 ${past ? pastEventCardClass : ''}`}>
              {past && (
                <div className="inline-block mb-2 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-white/10 text-muted-foreground uppercase tracking-wide">
                  Terminé
                </div>
              )}
              <h3 className="font-semibold text-lg mb-2">{jam.title || 'Bœuf musical'}</h3>
              <p className="text-sm mb-2" data-testid={`venue-jam-organizer-${jam.id}`}>
                {jam.organizer_type === "host" && jam.jam_host_name
                  ? <span className="text-amber-300">🎤 Animé par <strong>{jam.jam_host_name}</strong>
                      <span className={`block text-xs mt-0.5 ${HOST_STATUS[jam.jam_host_status || "pending"].cls}`}>{HOST_STATUS[jam.jam_host_status || "pending"].label}</span></span>
                  : jam.organizer_type === "external" && jam.jam_host_name
                  ? <span className="text-amber-300">🎤 Animé par <strong>{jam.jam_host_name}</strong></span>
                  : <span className="text-muted-foreground">🏠 Organisé par l'établissement</span>}
              </p>
              {jam.organizer_type === "host" && jam.jam_host_status === "accepted" && jam.jam_host_musician_id && (
                <div className="mb-2"><TechSheetRequestButton kind="jams" eventId={jam.id} performerRef={jam.jam_host_musician_id} name={jam.jam_host_name} /></div>
              )}
              <div className="space-y-1 text-sm text-muted-foreground mb-3">
                <div className="flex items-center gap-2">
                  <Calendar className="w-4 h-4" />
                  <span>{new Date(jam.date).toLocaleDateString('fr-FR')}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4" />
                  <span>{jam.start_time} - {jam.end_time}</span>
                </div>
                <div className="flex items-center gap-2 mt-2">
                  <Users className="w-4 h-4 text-purple-400" />
                  <span className="text-purple-400 font-medium" data-testid={`jam-participants-count-${jam.id}`}>
                    {jam.participants_count || 0} participant{(jam.participants_count || 0) > 1 ? 's' : ''}
                  </span>
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                <PaymentQuickButton event={jam} kind="jam" />
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleEditEvent(jam, 'jam')}
                  className="flex-1 rounded-full"
                >
                  <Edit className="w-3 h-3 mr-1" />
                  Éditer
                </Button>
                <Button
                  variant="destructive"
                  size="sm"
                  onClick={() => handleDeleteEvent(jam.id, 'jam')}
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
