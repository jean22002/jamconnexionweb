import { Button } from "../ui/button";
import { MapPin, CalendarIcon, Check, Star } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../ui/dialog";
import ReviewModal from "../ui/ReviewModal";
import { toast } from "sonner";
import { useState } from "react";
import axios from "axios";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

function ParticipationCard({ participation, token, onReviewSuccess }) {
  const [reviewModalOpen, setReviewModalOpen] = useState(false);
  
  // Vérifier si l'événement est passé
  const isPastEvent = participation.event_date && new Date(participation.event_date) < new Date();
  
  const handleAddToCalendar = () => {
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
  };

  return (
    <div className="card-venue p-5">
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
        <div className="flex items-center gap-2">
          {/* Bouton Noter (uniquement si événement passé) */}
          {isPastEvent && !participation.has_reviewed && (
            <Button
              size="sm"
              variant="default"
              className="h-8 text-xs bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600"
              onClick={() => setReviewModalOpen(true)}
            >
              <Star className="w-3 h-3 mr-1" />
              Laisser un avis
            </Button>
          )}
          
          {/* Bouton Calendrier */}
          {participation.event_date && (
            <Button
              size="sm"
              variant="outline"
              className="h-8 text-xs"
              onClick={handleAddToCalendar}
            >
              <CalendarIcon className="w-3 h-3 mr-1" />
              Ajouter au calendrier
            </Button>
          )}
        </div>
      </div>
      
      {/* Modal de notation */}
      {isPastEvent && (
        <ReviewModal
          open={reviewModalOpen}
          onOpenChange={setReviewModalOpen}
          venue={{
            id: participation.venue_id,
            name: participation.venue_name || 'Établissement'
          }}
          event={{
            id: participation.event_id,
            title: participation.event_title || 
                   (participation.event_type === 'jam' ? 'Bœuf musical' :
                    participation.event_type === 'concert' ? 'Concert' :
                    participation.event_type === 'karaoke' ? 'Karaoké' :
                    participation.event_type === 'spectacle' ? 'Spectacle' : 'Événement'),
            date: new Date(participation.event_date).toLocaleDateString('fr-FR', {
              day: 'numeric',
              month: 'long',
              year: 'numeric'
            })
          }}
          token={token}
          onSuccess={() => {
            setReviewModalOpen(false);
            if (onReviewSuccess) {
              onReviewSuccess();
            }
          }}
        />
      )}
    </div>
  );
}

export default function ParticipationsTab({ participations, token }) {
  const [showExportModal, setShowExportModal] = useState(false);

  const handleDownloadAllCalendar = async () => {
    try {
      const response = await axios.get(
        `${API}/musicians/me/participations/calendar.ics`,
        { 
          headers: { Authorization: `Bearer ${token}` },
          responseType: 'blob'
        }
      );

      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', 'mes_participations.ics');
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);

      toast.success('📅 Toutes vos participations ont été téléchargées !');
    } catch (error) {
      console.error('Erreur lors du téléchargement:', error);
      toast.error('Erreur lors du téléchargement du calendrier');
    }
  };

  // Build 327r — Google n'importe pas un fichier en un clic : on télécharge puis on ouvre sa page d'import
  const handleAddAllToGoogle = async () => {
    await handleDownloadAllCalendar();
    window.open("https://calendar.google.com/calendar/u/0/r/settings/export", "_blank", "noopener");
  };

  return (
    <div className="glassmorphism rounded-2xl p-4 sm:p-6 overflow-hidden">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-4">
        <h2 className="font-heading font-semibold text-lg sm:text-xl">Mes Participations</h2>
        
        {participations.length > 0 && (
          <div className="flex items-center gap-2 flex-shrink-0">
            <Button
              onClick={() => setShowExportModal(true)}
              variant="default"
              size="sm"
              className="rounded-full text-xs sm:text-sm"
              data-testid="participations-add-all-calendar"
            >
              <CalendarIcon className="w-4 h-4 mr-1 sm:mr-2" />
              <span className="hidden sm:inline">Tout ajouter à mon agenda iOS ou Google</span>
              <span className="sm:hidden">Tout ajouter à mon agenda</span>
            </Button>
          </div>
        )}
      </div>

      {participations.length === 0 ? (
        <div className="text-center py-12 text-muted-foreground">
          <CalendarIcon className="w-12 h-12 mx-auto mb-4 opacity-50" />
          <p>Vous n'avez pas encore marqué de participation</p>
          <p className="text-sm mt-2">Consultez la carte pour découvrir les événements</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {participations.map((participation) => (
            <ParticipationCard 
              key={participation.id} 
              participation={participation}
              token={token}
              onReviewSuccess={() => {
                // Optionnel : rafraîchir les participations
                toast.success('Merci pour votre avis ! 🎉');
              }}
            />
          ))}
        </div>
      )}

      {/* Export Calendar Modal */}
      <Dialog open={showExportModal} onOpenChange={setShowExportModal}>
        <DialogContent className="max-w-2xl glassmorphism border-white/10">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <CalendarIcon className="w-5 h-5 text-primary" />
              Tout ajouter à mon agenda
            </DialogTitle>
          </DialogHeader>
          
          <div className="space-y-4">
            <p className="text-sm text-muted-foreground">Toutes vos participations ({participations.length}) sont ajoutées d'un coup. Pensez à recommencer après de nouvelles participations.</p>
            <button type="button" onClick={handleDownloadAllCalendar} data-testid="participations-add-ios"
              className="w-full text-left bg-white/5 border border-white/10 hover:border-primary/50 rounded-xl p-4 transition-colors">
              <p className="font-heading font-semibold">🍏 Agenda Apple (iPhone, iPad, Mac)</p>
              <p className="text-xs text-muted-foreground mt-1">Le fichier s'ouvre dans Calendrier : touchez « Ajouter tout » (sur Mac : choisissez le calendrier puis « OK »).</p>
            </button>
            <button type="button" onClick={handleAddAllToGoogle} data-testid="participations-add-google"
              className="w-full text-left bg-white/5 border border-white/10 hover:border-primary/50 rounded-xl p-4 transition-colors">
              <p className="font-heading font-semibold">📅 Google Agenda</p>
              <p className="text-xs text-muted-foreground mt-1">Le fichier mes_participations.ics est téléchargé et la page d'import de Google Agenda s'ouvre : cliquez sur « Sélectionner un fichier », choisissez-le, puis « Importer ».</p>
            </button>

            <div className="text-center">
              <Button onClick={() => setShowExportModal(false)} variant="ghost" size="sm">
                Fermer
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
