import React, { useState, useEffect } from 'react';
import { Loader2, CalendarIcon, Check, Clock, MapPin, Music, Users, Download, Link2, Copy, Plus, Pencil, Trash2 } from "lucide-react";
import BandManualEventForm, { MANUAL_TYPES } from "./BandManualEventForm";
import { Button } from "../../../components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../../../components/ui/dialog";
import Calendar from "../../../components/Calendar";
import { formatEventDate } from "../../../utils/dateFormatting";
import axios from 'axios';
import { BandAvailabilityAdmin } from '../../../components/availability/BandAvailabilityAdmin';
import { BandGusoProgress } from '../../../components/guso/BandGusoProgress';
import { toast } from 'sonner';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function BandPlanningTab({ bandId, bandName, token }) {
  const [loading, setLoading] = useState(true);
  const [currentMonth, setCurrentMonth] = useState(new Date());
  const [eventsByDate, setEventsByDate] = useState({});
  const [selectedDate, setSelectedDate] = useState(null);
  const [showEventModal, setShowEventModal] = useState(false);
  const [showExportModal, setShowExportModal] = useState(false);
  const [subscriptionUrl, setSubscriptionUrl] = useState("");
  const [isAdmin, setIsAdmin] = useState(false);
  const [form, setForm] = useState(null);

  useEffect(() => {
    if (!bandId) return;
    axios.get(`${API}/bands/${bandId}/me`, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => setIsAdmin(!!r.data.is_admin)).catch(() => setIsAdmin(false));
  }, [bandId, token]);

  const errMsg = (e) => { const d = e.response?.data?.detail; return typeof d === "string" ? d : d?.message || "Erreur"; };
  const saveManual = async (data) => {
    const h = { headers: { Authorization: `Bearer ${token}` } };
    try {
      if (data.id) await axios.put(`${API}/bands/${bandId}/events/${data.id}`, data, h);
      else await axios.post(`${API}/bands/${bandId}/events`, data, h);
      toast.success(data.id ? "Événement modifié, les membres sont prévenus" : "Événement ajouté, les membres sont prévenus");
      setForm(null); setShowEventModal(false); fetchBandEvents();
    } catch (e) { toast.error(errMsg(e)); }
  };
  const deleteManual = async (ev) => {
    if (!window.confirm("Supprimer cet événement ? Les membres seront prévenus.")) return;
    try {
      await axios.delete(`${API}/bands/${bandId}/events/${ev.id}`, { headers: { Authorization: `Bearer ${token}` } });
      toast.success("Événement supprimé"); setShowEventModal(false); fetchBandEvents();
    } catch (e) { toast.error(errMsg(e)); }
  };

  // Charger les événements du groupe
  useEffect(() => {
    if (bandId) {
      fetchBandEvents();
    }
  }, [bandId, currentMonth]);

  const fetchBandEvents = async () => {
    setLoading(true);
    try {
      const response = await axios.get(
        `${API}/bands/${bandId}/events`,
        { 
          params: {
            month: currentMonth.getMonth() + 1,
            year: currentMonth.getFullYear()
          },
          headers: { Authorization: `Bearer ${token}` }
        }
      );

      // Organiser les événements par date
      const events = {};
      response.data.forEach(event => {
        const date = event.date;
        if (!events[date]) {
          events[date] = [];
        }
        events[date].push({
          ...event,
          manual_type: event.type,
          type: event.source === 'manual' ? 'manual_event' : (event.status === 'confirmed' && event.band_confirmation !== 'pending') ? 'confirmed_concert' : 'pending_concert'
        });
      });

      setEventsByDate(events);
    } catch (error) {
      console.error('Erreur lors du chargement des événements:', error);
      toast.error('Erreur lors du chargement du planning');
    } finally {
      setLoading(false);
    }
  };

  // Build 327x — confirmer / décliner une date ajoutée par un établissement
  const [declining, setDeclining] = useState(null); // Build 327y — { id, reason, comment }
  const answerConfirmation = async (event, accept) => {
    try {
      await axios.post(`${API}/bands/${bandId}/concerts/${event.id}/confirmation`,
        accept ? { accept } : { accept, reason: declining?.reason, comment: declining?.comment || "" },
        { headers: { Authorization: `Bearer ${token}` } });
      toast.success(accept ? "Date confirmée — l'établissement est prévenu" : "Date déclinée — l'établissement est prévenu");
      setShowEventModal(false); setDeclining(null); fetchBandEvents();
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Réponse impossible");
    }
  };

  const handleDateClick = (date) => {
    setSelectedDate(date);
    if (eventsByDate[date] && eventsByDate[date].length > 0) {
      setShowEventModal(true);
    } else if (isAdmin) {
      setForm({ date });
    }
  };

  const handleShowEventOnMap = (event) => {
    // TODO: Implémenter l'affichage sur la carte
    console.log('Show event on map:', event);
  };

  const handleDownloadCalendar = async () => {
    try {
      const response = await axios.get(
        `${API}/bands/${bandId}/calendar.ics`,
        { 
          headers: { Authorization: `Bearer ${token}` },
          responseType: 'blob'
        }
      );

      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${bandName.replace(/\s+/g, '_')}_planning.ics`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);

      toast.success('📅 Fichier .ics téléchargé ! Importez-le dans votre calendrier.');
    } catch (error) {
      console.error('Erreur lors du téléchargement:', error);
      toast.error('Erreur lors du téléchargement du calendrier');
    }
  };

  const handleShowSubscriptionUrl = () => {
    // Generate subscription URL
    const url = `${API}/bands/${bandId}/calendar.ics`;
    setSubscriptionUrl(url);
    setShowExportModal(true);
  };

  const handleCopySubscriptionUrl = async () => {
    try {
      await navigator.clipboard.writeText(subscriptionUrl);
      toast.success('✅ Lien copié ! Collez-le dans les paramètres de votre calendrier.');
    } catch (error) {
      toast.error('Erreur lors de la copie du lien');
    }
  };

  return (
    <div className="glassmorphism rounded-2xl p-6">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <h2 className="font-heading font-semibold text-2xl flex items-center gap-2">
            <CalendarIcon className="w-6 h-6 text-primary" />
            Planning du Groupe
          </h2>
          <div className="flex items-center gap-2 px-3 py-1 bg-primary/10 rounded-full">
            <Users className="w-4 h-4 text-primary" />
            <span className="text-sm font-medium">{bandName}</span>
          </div>
        </div>
        
        <div className="flex items-center gap-2">
          {isAdmin && (
            <Button onClick={() => setForm({ date: new Date().toISOString().slice(0, 10) })} className="rounded-full gap-2" data-testid="band-event-add">
              <Plus className="w-4 h-4" /> Ajouter un événement
            </Button>
          )}
          <Button
            onClick={handleDownloadCalendar}
            variant="outline"
            size="sm"
            className="rounded-full"
          >
            <Download className="w-4 h-4 mr-2" />
            Télécharger .ics
          </Button>
          <Button
            onClick={handleShowSubscriptionUrl}
            variant="default"
            size="sm"
            className="rounded-full"
          >
            <Link2 className="w-4 h-4 mr-2" />
            S&apos;abonner au calendrier
          </Button>
        </div>
      </div>

      <div className="p-3 bg-blue-500/10 border border-blue-500/20 rounded-lg mb-6">
        <p className="text-sm text-muted-foreground">
          🎵 <span className="font-semibold">Planning partagé</span> - Tous les membres du groupe peuvent voir les concerts et événements
        </p>
      </div>

      {loading ? (
        <div className="text-center py-12">
          <Loader2 className="w-12 h-12 mx-auto mb-4 animate-spin text-primary" />
          <p className="text-muted-foreground">Chargement du planning...</p>
        </div>
      ) : (
        <>
          <Calendar
            currentMonth={currentMonth}
            onMonthChange={setCurrentMonth}
            onDateClick={handleDateClick}
            bookedDates={Object.keys(eventsByDate)}
            eventsByDate={Object.fromEntries(Object.entries(eventsByDate).map(([d, evs]) => [d, evs.some((e) => e.manual_type === "spectacle") ? "spectacle" : "concert"]))}
            concerts={[]}
            jams={[]}
            karaokes={[]}
            spectacles={[]}
            planningSlots={[]}
            myApplications={[]}
          />

          {/* Event Details Modal */}
          <Dialog open={showEventModal} onOpenChange={setShowEventModal}>
            <DialogContent className="max-w-2xl glassmorphism border-white/10">
              <DialogHeader>
                <DialogTitle>
                  Événements du {formatEventDate(selectedDate, 'full')}
                </DialogTitle>
              </DialogHeader>
              
              <div className="space-y-4 max-h-[60vh] overflow-y-auto">
                {selectedDate && eventsByDate[selectedDate]?.map((event, idx) => (
                  <div key={idx} className="bg-white/5 border border-white/10 rounded-xl p-5">
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-2">
                          {event.type === 'confirmed_concert' && (
                            <span className="px-3 py-1 bg-green-500/20 text-green-400 text-xs rounded-full flex items-center gap-1">
                              <Check className="w-3 h-3" />
                              Concert Confirmé
                            </span>
                          )}
                          {event.type === 'manual_event' ? (
                            <span className="px-3 py-1 bg-primary/20 text-primary text-xs rounded-full" data-testid={`band-event-manual-badge-${event.id}`}>
                              ✍️ {MANUAL_TYPES[event.manual_type] || "Ajouté par le groupe"}
                            </span>
                          ) : (
                            <span className="px-3 py-1 bg-white/10 text-xs rounded-full">Via Jam Connexion</span>
                          )}
                          {event.type === 'pending_concert' && (
                            <span className="px-3 py-1 bg-yellow-500/20 text-yellow-400 text-xs rounded-full flex items-center gap-1">
                              <Clock className="w-3 h-3" />
                              En Attente
                            </span>
                          )}
                        </div>
                        
                        {event.band_confirmation === 'pending' && (
                          <div className="mb-3 p-3 rounded-lg bg-amber-500/10 border border-amber-500/30" data-testid={`band-confirmation-${event.id}`}>
                            <p className="text-sm text-amber-200">⏳ Date ajoutée par l’établissement : {isAdmin ? "confirmez-vous votre venue ?" : "en attente de la confirmation de l’administrateur du groupe."}</p>
                            {isAdmin && (
                              <div className="flex gap-2 mt-2">
                                <Button size="sm" className="rounded-full" onClick={() => answerConfirmation(event, true)} data-testid={`band-confirm-${event.id}`}>
                                  <Check className="w-4 h-4 mr-1" /> Confirmer
                                </Button>
                                <Button size="sm" variant="outline" className="rounded-full text-red-300" onClick={() => setDeclining({ id: event.id, reason: null, comment: "" })} data-testid={`band-decline-${event.id}`}>
                                  Décliner
                                </Button>
                              </div>
                            )}
                            {isAdmin && declining?.id === event.id && (
                              <div className="mt-3 space-y-2" data-testid={`band-decline-form-${event.id}`}>
                                <p className="text-xs text-muted-foreground">Pourquoi déclinez-vous ? L’établissement verra votre réponse.</p>
                                <div className="flex flex-wrap gap-2">
                                  {[["indisponible", "📅 Indisponible"], ["cachet", "💶 Cachet"], ["distance", "🚗 Distance"], ["autre", "✏️ Autre"]].map(([k, l]) => (
                                    <button key={k} type="button" onClick={() => setDeclining({ ...declining, reason: k })} aria-pressed={declining.reason === k}
                                      data-testid={`band-decline-reason-${k}`}
                                      className={`px-3 py-1 rounded-full text-xs border transition-colors ${declining.reason === k ? "bg-red-500/20 border-red-400/60 text-white" : "border-white/15 text-muted-foreground hover:border-red-400/40"}`}>
                                      {l}
                                    </button>
                                  ))}
                                </div>
                                <textarea value={declining.comment} maxLength={300} rows={2}
                                  onChange={(e) => setDeclining({ ...declining, comment: e.target.value })}
                                  placeholder="Un mot pour l'établissement (facultatif) : autre date possible, cachet souhaité…"
                                  className="w-full p-2 rounded-lg bg-black/30 border border-white/10 text-sm" data-testid={`band-decline-comment-${event.id}`} />
                                <div className="flex gap-2">
                                  <Button size="sm" variant="destructive" className="rounded-full" disabled={!declining.reason}
                                    onClick={() => answerConfirmation(event, false)} data-testid={`band-decline-submit-${event.id}`}>
                                    Confirmer le refus
                                  </Button>
                                  <Button size="sm" variant="ghost" className="rounded-full" onClick={() => setDeclining(null)}>Annuler</Button>
                                </div>
                              </div>
                            )}
                          </div>
                        )}
                        {event.band_confirmation === 'confirmed' && (
                          <p className="mb-2 text-xs text-green-300" data-testid={`band-confirmed-${event.id}`}>✓ Confirmé par le groupe</p>
                        )}
                        <h3 className="font-heading font-semibold text-lg">{event.type === 'manual_event' ? event.title : event.venue_name}</h3>
                        {event.type === 'manual_event' && event.venue_name && <p className="text-sm text-muted-foreground">{event.venue_name}</p>}
                        
                        <div className="space-y-2 mt-3">
                          {event.start_time && (
                            <div className="flex items-center gap-2 text-sm">
                              <Clock className="w-4 h-4 text-primary" />
                              <span>{event.start_time}</span>
                              {event.end_time && ` - ${event.end_time}`}
                            </div>
                          )}
                          
                          <div className="flex items-center gap-2 text-sm">
                            <MapPin className="w-4 h-4 text-primary" />
                            <span>{event.venue_city || 'Ville non renseignée'}</span>
                          </div>
                          
                          <div className="flex items-center gap-2 text-sm">
                            <Music className="w-4 h-4 text-primary" />
                            <span className="font-medium">{bandName}</span>
                          </div>

                          {event.description && (
                            <div className="mt-3 p-3 bg-white/5 rounded-lg">
                              <p className="text-sm text-muted-foreground">{event.description}</p>
                            </div>
                          )}

                          {event.payment_method && (
                            <div className="mt-3 flex items-center gap-2">
                              <span className="text-xs px-2 py-1 bg-primary/20 text-primary rounded">
                                {event.payment_method === 'guso' ? '🎫 GUSO' : 
                                 event.payment_method === 'facture' ? '📄 Facture' : 
                                 '🎸 Promotion'}
                              </span>
                              {event.amount && event.payment_method !== 'promotion' && (
                                <span className="text-sm font-semibold">{event.amount}€</span>
                              )}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="flex gap-2 mt-4">
                      {event.type === 'manual_event' ? (
                        isAdmin && (
                          <>
                            <Button variant="outline" size="sm" className="rounded-full" onClick={() => setForm({ ...event, type: event.manual_type || "concert" })} data-testid={`band-event-edit-${event.id}`}>
                              <Pencil className="w-3 h-3 mr-2" /> Modifier
                            </Button>
                            <Button variant="outline" size="sm" className="rounded-full text-red-400" onClick={() => deleteManual(event)} data-testid={`band-event-delete-${event.id}`}>
                              <Trash2 className="w-3 h-3 mr-2" /> Supprimer
                            </Button>
                          </>
                        )
                      ) : (
                        <Button variant="outline" size="sm" onClick={() => handleShowEventOnMap(event)} className="rounded-full">
                          <MapPin className="w-3 h-3 mr-2" />
                          Voir sur la carte
                        </Button>
                      )}
                    </div>
                  </div>
                ))}

                {isAdmin && selectedDate && (
                  <Button className="w-full rounded-full gap-2" onClick={() => setForm({ date: selectedDate })} data-testid="band-event-add-same-day">
                    <Plus className="w-4 h-4" /> Ajouter un événement ce jour
                  </Button>
                )}
                {selectedDate && (!eventsByDate[selectedDate] || eventsByDate[selectedDate].length === 0) && (
                  <div className="text-center py-8">
                    <CalendarIcon className="w-12 h-12 mx-auto mb-2 opacity-30" />
                    <p className="text-muted-foreground">Aucun événement ce jour-là</p>
                  </div>
                )}
              </div>
            </DialogContent>
          </Dialog>

          {isAdmin && <BandAvailabilityAdmin bandId={bandId} token={token} />}
          {isAdmin && <BandGusoProgress bandId={bandId} />}

          {form && <BandManualEventForm initial={form} onClose={() => setForm(null)} onSubmit={saveManual} />}

          {/* Export Calendar Modal */}
          <Dialog open={showExportModal} onOpenChange={setShowExportModal}>
            <DialogContent className="max-w-2xl glassmorphism border-white/10">
              <DialogHeader>
                <DialogTitle className="flex items-center gap-2">
                  <CalendarIcon className="w-5 h-5 text-primary" />
                  Exporter vers Google Agenda / iOS
                </DialogTitle>
              </DialogHeader>
              
              <div className="space-y-6">
                {/* Option 1: Télécharger le fichier */}
                <div className="bg-white/5 border border-white/10 rounded-xl p-5">
                  <div className="flex items-start gap-3 mb-3">
                    <div className="w-10 h-10 rounded-full bg-primary/20 flex items-center justify-center flex-shrink-0">
                      <Download className="w-5 h-5 text-primary" />
                    </div>
                    <div className="flex-1">
                      <h3 className="font-heading font-semibold text-lg mb-1">Option 1 : Télécharger le fichier</h3>
                      <p className="text-sm text-muted-foreground mb-3">
                        Téléchargez le fichier .ics et importez-le manuellement dans votre application de calendrier.
                        Cette option crée un <strong>instantané unique</strong> (ne se met pas à jour automatiquement).
                      </p>
                      <Button onClick={handleDownloadCalendar} variant="outline" size="sm" className="rounded-full">
                        <Download className="w-4 h-4 mr-2" />
                        Télécharger {bandName}_planning.ics
                      </Button>
                    </div>
                  </div>
                  <div className="ml-13 text-xs text-muted-foreground bg-blue-500/10 p-3 rounded-lg">
                    <p className="font-semibold mb-1">📱 Comment importer :</p>
                    <ul className="list-disc list-inside space-y-1">
                      <li><strong>Google Agenda</strong> : Paramètres → Importer et exporter → Sélectionner le fichier</li>
                      <li><strong>iOS</strong> : Ouvrir le fichier → Ajouter tous les événements</li>
                      <li><strong>Outlook</strong> : Fichier → Ouvrir et exporter → Importer</li>
                    </ul>
                  </div>
                </div>

                {/* Option 2: URL d'abonnement */}
                <div className="bg-white/5 border border-primary/30 rounded-xl p-5">
                  <div className="flex items-start gap-3 mb-3">
                    <div className="w-10 h-10 rounded-full bg-green-500/20 flex items-center justify-center flex-shrink-0">
                      <Link2 className="w-5 h-5 text-green-400" />
                    </div>
                    <div className="flex-1">
                      <h3 className="font-heading font-semibold text-lg mb-1 flex items-center gap-2">
                        Option 2 : S&apos;abonner au calendrier
                        <span className="text-xs px-2 py-1 bg-green-500/20 text-green-400 rounded-full">Recommandé</span>
                      </h3>
                      <p className="text-sm text-muted-foreground mb-3">
                        Utilisez ce lien pour vous abonner au planning. Les événements se <strong>synchronisent automatiquement</strong> !
                      </p>
                      
                      {/* URL Box */}
                      <div className="flex items-center gap-2 mb-3">
                        <div className="flex-1 bg-black/30 rounded-lg p-3 border border-white/10">
                          <code className="text-xs text-primary break-all">{subscriptionUrl}</code>
                        </div>
                        <Button onClick={handleCopySubscriptionUrl} variant="outline" size="sm">
                          <Copy className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  </div>
                  
                  <div className="ml-13 text-xs text-muted-foreground bg-green-500/10 p-3 rounded-lg">
                    <p className="font-semibold mb-1">🔄 Comment s&apos;abonner :</p>
                    <ul className="list-disc list-inside space-y-1">
                      <li><strong>Google Agenda</strong> : Autres agendas (+) → À partir de l&apos;URL → Coller le lien</li>
                      <li><strong>iOS</strong> : Réglages → Calendrier → Comptes → Ajouter un compte → Autre → S&apos;abonner à un calendrier</li>
                      <li><strong>Outlook</strong> : Ajouter un calendrier → S&apos;abonner à partir du web → Coller le lien</li>
                    </ul>
                  </div>
                </div>

                <div className="text-center">
                  <Button onClick={() => setShowExportModal(false)} variant="ghost" size="sm">
                    Fermer
                  </Button>
                </div>
              </div>
            </DialogContent>
          </Dialog>
        </>
      )}
    </div>
  );
}
