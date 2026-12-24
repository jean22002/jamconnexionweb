import { PaymentQuickButton } from "../components/PaymentQuickButton";
import { Button } from "../../../components/ui/button";
import { TechSheetRequestButton } from "../../../components/TechSheetRequestButton";
import { HOST_STATUS } from "./JamOrganizerField";
import { Plus, Edit, Trash2, Calendar, Clock, Theater, Users } from "lucide-react";
import { sortEventsUpcomingFirst, isEventPast, pastEventCardClass } from "../../../utils/eventUtils";

export default function SpectacleTab({ 
  spectacles,
  handleOpenSpectacleDialog,
  handleEditEvent,
  handleDeleteEvent
}) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="font-heading font-semibold text-xl">Spectacles</h2>
        <Button 
          onClick={handleOpenSpectacleDialog}
          className="bg-primary hover:bg-primary/90 rounded-full gap-2"
        >
          <Plus className="w-4 h-4" /> Nouveau spectacle
        </Button>
      </div>

      {spectacles.length === 0 ? (
        <div className="glassmorphism rounded-2xl p-12 text-center">
          <Theater className="w-16 h-16 mx-auto mb-4 opacity-50" />
          <h3 className="text-lg font-semibold mb-2">Aucun spectacle</h3>
          <p className="text-muted-foreground mb-4">Créez votre premier spectacle</p>
          <Button 
            onClick={handleOpenSpectacleDialog}
            className="bg-primary hover:bg-primary/90 rounded-full"
          >
            <Plus className="w-4 h-4 mr-2" />
            Nouveau spectacle
          </Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {sortEventsUpcomingFirst(spectacles).map((spectacle) => {
            const past = isEventPast(spectacle);
            return (
            <div key={spectacle.id} className={`glassmorphism rounded-xl p-4 hover:border-cyan-500/50 transition-all border-2 border-cyan-500/20 ${past ? pastEventCardClass : ''}`}>
              {past && (
                <div className="inline-block mb-2 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-white/10 text-muted-foreground uppercase tracking-wide">
                  Terminé
                </div>
              )}
              <h3 className="font-semibold text-lg mb-2">{spectacle.title || 'Spectacle'}</h3>
              {spectacle.organizer_type === "host" && spectacle.jam_host_name && (
                <p className="text-sm mb-2 text-amber-300" data-testid={`venue-spectacle-host-${spectacle.id}`}>🎭 Joué par <strong>{spectacle.jam_host_name}</strong>
                  <span className={`block text-xs ${HOST_STATUS[spectacle.jam_host_status || "pending"].cls}`}>{HOST_STATUS[spectacle.jam_host_status || "pending"].label}</span></p>
              )}
              {spectacle.organizer_type === "host" && spectacle.jam_host_status === "accepted" && spectacle.jam_host_musician_id && (
                <div className="mb-2"><TechSheetRequestButton kind="spectacle" eventId={spectacle.id} performerRef={spectacle.jam_host_musician_id} name={spectacle.jam_host_name} /></div>
              )}
              <div className="space-y-1 text-sm text-muted-foreground mb-3">
                <div className="flex items-center gap-2">
                  <Calendar className="w-4 h-4" />
                  <span>{new Date(spectacle.date).toLocaleDateString('fr-FR')}</span>
                </div>
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4" />
                  <span>{spectacle.start_time} - {spectacle.end_time}</span>
                </div>
                <div className="flex items-center gap-2 mt-2">
                  <Users className="w-4 h-4 text-cyan-400" />
                  <span className="text-cyan-400 font-medium" data-testid={`spectacle-participants-count-${spectacle.id}`}>
                    {spectacle.participants_count || 0} participant{(spectacle.participants_count || 0) > 1 ? 's' : ''}
                  </span>
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                <PaymentQuickButton event={spectacle} kind="spectacle" />
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleEditEvent(spectacle, 'spectacle')}
                  className="flex-1 rounded-full"
                >
                  <Edit className="w-3 h-3 mr-1" />
                  Éditer
                </Button>
                <Button
                  variant="destructive"
                  size="sm"
                  onClick={() => handleDeleteEvent(spectacle.id, 'spectacle')}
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
