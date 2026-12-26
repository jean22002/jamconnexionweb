import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../../../components/ui/dialog";
import { JamOrganizerField } from "../tabs/JamOrganizerField";
import { RegisteredSuggestion, findRegistered, bandFromMatch } from "../components/RegisteredSuggestion";
import { Button } from "../../../components/ui/button";
import { Input } from "../../../components/ui/input";
import { Label } from "../../../components/ui/label";
import { Textarea } from "../../../components/ui/textarea";
import { Switch } from "../../../components/ui/switch";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../../../components/ui/select";
import { TimeSelect } from "../../../components/ui/time-select";
import { Music, X, Loader2, Trash2, Eye, MessageSquare, Heart, FileText, Upload, Camera, Paperclip, Check } from "lucide-react";
import { 
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "../../../components/ui/dropdown-menu";
import { MUSIC_STYLES_LIST } from "../../../data/music-styles";
import { toast } from "sonner";
import axios from "axios";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

/**
 * EventDetailsDialog - Modale d'affichage/édition d'événement
 * 
 * Composant extrait de VenueDashboard.jsx pour réduire la taille du fichier principal.
 * Gère l'affichage et la modification des événements (concerts, jams, karaokes, spectacles, etc.)
 * 
 * @param {boolean} isOpen - État d'ouverture de la modale
 * @param {function} onClose - Callback de fermeture
 * @param {object} selectedEvent - Événement sélectionné
 * @param {function} setSelectedEvent - Setter pour l'événement
 * @param {string} selectedEventType - Type d'événement (concert, jam, etc.)
 * @param {function} setSelectedEventType - Setter pour le type
 * @param {boolean} isEditing - Mode édition activé
 * @param {function} setIsEditing - Setter pour le mode édition
 * @param {object} newBand - Nouveau groupe à ajouter
 * @param {function} setNewBand - Setter pour le nouveau groupe
 * @param {array} bandSuggestions - Suggestions de groupes
 * @param {boolean} showBandSuggestions - Afficher les suggestions
 * @param {function} setShowBandSuggestions - Setter pour l'affichage des suggestions
 * @param {function} handleDeleteEvent - Fonction de suppression
 * @param {function} handleSaveEvent - Fonction de sauvegarde
 * @param {string} profile - Profil de l'établissement (pour la validation)
 * @param {string} token - Token JWT pour l'authentification
 * @param {function} setConcerts - Setter pour mettre à jour la liste des concerts
 * @param {function} setJams - Setter pour mettre à jour la liste des jams
 * @param {function} setKaraokes - Setter pour mettre à jour la liste des karaokés
 * @param {function} setSpectacles - Setter pour mettre à jour la liste des spectacles
 */
const StatusRow = ({ label, value, options, onChange, testId }) => (
  <div className="flex flex-wrap items-center gap-2">
    <span className="text-sm font-semibold w-24">{label}</span>
    {options.map(([v, l]) => (
      <button key={v} type="button" onClick={() => onChange(v)} aria-pressed={value === v} data-testid={`${testId}-${v}`}
        className={`px-3 py-1.5 rounded-full text-xs border transition-colors ${value === v ? "bg-primary/25 border-primary/60 text-white" : "border-white/10 text-muted-foreground hover:border-primary/40"}`}>
        {l}
      </button>
    ))}
  </div>
);

export function EventDetailsDialog({
  isOpen,
  onClose,
  selectedEvent,
  setSelectedEvent,
  selectedEventType,
  setSelectedEventType,
  isEditing,
  setIsEditing,
  newBand,
  setNewBand,
  bandSuggestions,
  showBandSuggestions,
  setShowBandSuggestions,
  handleDeleteEvent,
  handleSaveEvent,
  profile,
  token,
  setConcerts,
  setJams,
  setKaraokes,
  setSpectacles
}) {
  
  const handleClose = (open) => {
    if (!open) {
      setSelectedEvent(null);
      setSelectedEventType(null);
      setIsEditing(false);
    }
    onClose(open);
  };

  const downloadSingleInvoice = async (filename) => {
    try {
      const invoiceUrl = (String(filename).startsWith("/api/files/") ? `${process.env.REACT_APP_BACKEND_URL}${filename}?token=${localStorage.getItem("token")}` : `${API}/invoices/${filename}`); // Build 279 — factures protégées /api/files
      window.open(invoiceUrl, '_blank');
      toast.success("Facture ouverte dans un nouvel onglet");
    } catch (error) {
      toast.error("Erreur lors de l'ouverture de la facture");
      console.error('Error opening invoice:', error);
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="glassmorphism border-white/10 max-w-2xl max-h-[90vh] overflow-y-auto" aria-describedby="event-details-description"
        onOpenAutoFocus={(e) => e.preventDefault()}>
        <DialogHeader>
          <DialogTitle className="font-heading">
            {isEditing ? 'Modifier' : 'Détails'} {
              selectedEventType === 'concert' ? 'du Concert' : 
              selectedEventType === 'jam' ? 'du Bœuf' :
              selectedEventType === 'karaoke' ? 'du Karaoké' :
              selectedEventType === 'spectacle' ? 'du Spectacle' :
              selectedEventType === 'slot' ? 'du Créneau' :
              selectedEventType === 'application' ? 'de la Candidature' :
              'de l\'événement'
            }
          </DialogTitle>
          <p id="event-details-description" className="sr-only">
            Détails et modification de l'événement sélectionné
          </p>
        </DialogHeader>

        {selectedEvent && (
          <div className="space-y-4 mt-4">
            {/* Build 327c — statut de la prestation et du paiement */}
            {isEditing && ["concert", "jam", "karaoke", "spectacle"].includes(selectedEventType) && (
              <div className="p-3 rounded-xl border border-white/10 bg-black/20 space-y-3" data-testid="event-status-block">
                {selectedEventType === "concert" && (
                  <StatusRow label="Prestation" value={selectedEvent.status || "confirmed"} testId="event-status"
                    options={[["pending", "⏳ En attente"], ["confirmed", "✅ Validé"]]}
                    onChange={(v) => setSelectedEvent({ ...selectedEvent, status: v })} />
                )}
                <StatusRow label="Paiement" value={selectedEvent.payment_status || "pending"} testId="event-payment-status"
                  options={[["pending", "⏳ En attente"], ["paid", "💶 Payé"], ["cancelled", "✕ Annulé"]]}
                  onChange={(v) => setSelectedEvent({ ...selectedEvent, payment_status: v })} />
                {selectedEvent.payment_method !== "promotion" && (
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-semibold w-24">Montant (€)</span>
                    <input type="number" min="0" step="0.01" value={selectedEvent.amount ?? ""}
                      onChange={(e) => setSelectedEvent({ ...selectedEvent, amount: e.target.value === "" ? null : parseFloat(e.target.value) })}
                      placeholder="Cachet / prestation" className="w-36 h-9 px-3 rounded-full bg-black/30 border border-white/10 text-sm"
                      data-testid="event-amount-input" />
                    <span className="text-xs text-muted-foreground">Repris dans la comptabilité et chez l’artiste</span>
                  </div>
                )}
                <p className="text-xs text-muted-foreground">Pensez à cliquer sur « Enregistrer » en bas de la fenêtre.</p>
              </div>
            )}
            {/* Date et Horaires */}
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label>Date</Label>
                <Input
                  type="date"
                  value={selectedEvent.date || ''}
                  onChange={(e) => setSelectedEvent({ ...selectedEvent, date: e.target.value })}
                  className="bg-black/20 border-white/10"
                  disabled={!isEditing}
                  onKeyDown={(e) => e.preventDefault()}
                  style={{ caretColor: 'transparent' }}
                />
              </div>
              <div className="space-y-2">
                <Label>Horaire de début</Label>
                {isEditing ? (
                  <TimeSelect
                    value={selectedEvent.start_time || ''}
                    onChange={(value) => setSelectedEvent({ ...selectedEvent, start_time: value })}
                    placeholder="Heure de début"
                  />
                ) : (
                  <Input
                    type="text"
                    value={selectedEvent.start_time || ''}
                    className="bg-black/20 border-white/10"
                    disabled
                  />
                )}
              </div>
            </div>

            <div className="space-y-2">
              <Label>Horaire de fin</Label>
              {isEditing ? (
                <TimeSelect
                  value={selectedEvent.end_time || ''}
                  onChange={(value) => setSelectedEvent({ ...selectedEvent, end_time: value })}
                  placeholder="Heure de fin"
                />
              ) : (
                <Input
                  type="text"
                  value={selectedEvent.end_time || ''}
                  className="bg-black/20 border-white/10"
                  disabled
                />
              )}
            </div>

            {/* Champs spécifiques au Concert */}
            {selectedEventType === 'concert' && (
              <>
                <div className="space-y-2">
                  <Label>Titre</Label>
                  <Input
                    value={selectedEvent.title || ''}
                    onChange={(e) => setSelectedEvent({ ...selectedEvent, title: e.target.value })}
                    className="bg-black/20 border-white/10"
                    disabled={!isEditing}
                  />
                </div>

                {/* Musical Styles Section for Concert */}
                <div className="space-y-2">
                  <Label className="flex items-center gap-2">
                    <Music className="w-4 h-4" />
                    Styles musicaux
                  </Label>
                  {isEditing ? (
                    <>
                      <Select 
                        value="" 
                        onValueChange={(value) => {
                          if (value && !selectedEvent.music_styles?.includes(value)) {
                            setSelectedEvent({ 
                              ...selectedEvent, 
                              music_styles: [...(selectedEvent.music_styles || []), value] 
                            });
                          }
                        }}
                      >
                        <SelectTrigger className="bg-black/20 border-white/10">
                          <SelectValue placeholder="Sélectionnez un style" />
                        </SelectTrigger>
                        <SelectContent className="bg-background border-white/10 max-h-[300px] overflow-y-auto">
                          {MUSIC_STYLES_LIST.map(style => (
                            <SelectItem 
                              key={style} 
                              value={style}
                              disabled={selectedEvent.music_styles?.includes(style)}
                            >
                              {style}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      {selectedEvent.music_styles && selectedEvent.music_styles.length > 0 && (
                        <div className="flex flex-wrap gap-2 mt-2">
                          {selectedEvent.music_styles.map((style, idx) => (
                            <span 
                              key={idx} 
                              className="px-3 py-1 bg-primary/20 text-primary rounded-full text-sm flex items-center gap-2"
                            >
                              {style}
                              <button 
                                type="button"
                                onClick={() => setSelectedEvent({ 
                                  ...selectedEvent, 
                                  music_styles: selectedEvent.music_styles.filter((_, i) => i !== idx) 
                                })}
                                className="hover:text-primary-foreground"
                              >
                                <X className="w-3 h-3" />
                              </button>
                            </span>
                          ))}
                        </div>
                      )}
                    </>
                  ) : (
                    <div className="flex flex-wrap gap-2">
                      {selectedEvent.music_styles && selectedEvent.music_styles.length > 0 ? (
                        selectedEvent.music_styles.map((style, idx) => (
                          <span 
                            key={idx} 
                            className="px-3 py-1 bg-primary/20 text-primary rounded-full text-sm"
                          >
                            {style}
                          </span>
                        ))
                      ) : (
                        <p className="text-sm text-muted-foreground">Aucun style défini</p>
                      )}
                    </div>
                  )}
                </div>

                <div className="space-y-2">
                  <Label>Description</Label>
                  <Textarea
                    value={selectedEvent.description || ''}
                    onChange={(e) => setSelectedEvent({ ...selectedEvent, description: e.target.value })}
                    className="bg-black/20 border-white/10"
                    rows={3}
                    disabled={!isEditing}
                  />
                </div>

                <div className="space-y-2">
                  <Label>Prix</Label>
                  <Input
                    value={selectedEvent.price || ''}
                    onChange={(e) => setSelectedEvent({ ...selectedEvent, price: e.target.value })}
                    placeholder="Ex: 10€"
                    className="bg-black/20 border-white/10"
                    disabled={!isEditing}
                  />
                </div>

                {/* Section Artistes/Groupes */}
                <div className="space-y-2">
                  <Label>Artistes / Groupes</Label>
                  
                  {isEditing ? (
                    // Mode édition : permettre d'ajouter/supprimer des groupes
                    <div className="space-y-3">
                      {/* Formulaire d'ajout de groupe */}
                      <div className="p-4 border border-white/10 rounded-xl space-y-3">
                        <div className="relative">
                          <Input 
                            placeholder="Nom du groupe (commencez à taper pour rechercher)" 
                            value={newBand.name} 
                            onChange={(e) => setNewBand({ ...newBand, name: e.target.value, id: null, musician_id: "" })} 
                            data-testid="edit-band-name-input"
                            onFocus={() => {
                              if (bandSuggestions.length > 0) setShowBandSuggestions(true);
                            }}
                            className="bg-black/20 border-white/10" 
                          />
                          
                          {/* Suggestions dropdown */}
                          {showBandSuggestions && bandSuggestions.length > 0 && (
                            <div className="absolute z-50 w-full mt-1 bg-background border border-white/10 rounded-lg shadow-lg max-h-60 overflow-y-auto">
                              {bandSuggestions.map((band, idx) => (
                                <button
                                  key={idx}
                                  type="button"
                                  onClick={() => {
                                    setNewBand({ ...newBand, ...bandFromMatch(band), members_count: band.members_count || 0 });
                                    setShowBandSuggestions(false);
                                    toast.success(`Groupe "${band.name}" sélectionné`);
                                  }}
                                  className="w-full px-4 py-3 text-left hover:bg-white/5 transition-colors border-b border-white/5 last:border-0"
                                >
                                  <div className="flex items-start justify-between">
                                    <div>
                                      <p className="font-semibold text-white">{band.name}</p>
                                      <p className="text-xs text-muted-foreground">
                                        {band.members_count && `${band.members_count} membres`}
                                      </p>
                                    </div>
                                  </div>
                                </button>
                              ))}
                            </div>
                          )}
                        </div>
                        
                        {!newBand.id && (
                          <RegisteredSuggestion name={newBand.name} testId="edit-band-suggestion"
                            onLink={(m) => setNewBand({ ...newBand, ...bandFromMatch(m), members_count: m.members_count || newBand.members_count || 0 })} />
                        )}
                        {newBand.id && <p className="text-xs text-green-300" data-testid="edit-band-linked">✓ Groupe inscrit : la date sera ajoutée à son planning</p>}
                        <div className="space-y-2">
                          <Label>Nombre de membres du groupe</Label>
                          <Input 
                            type="number" 
                            min="1"
                            placeholder="Ex: 4" 
                            value={newBand.members_count || ""} 
                            onChange={(e) => setNewBand({ ...newBand, members_count: parseInt(e.target.value) || 0 })} 
                            className="bg-black/20 border-white/10" 
                          />
                        </div>
                        
                        <Button 
                          type="button" 
                          onClick={() => {
                            if (newBand.name) {
                              setSelectedEvent({ 
                                ...selectedEvent, 
                                bands: [...(selectedEvent.bands || []), { ...newBand }] 
                              });
                              setNewBand({ name: "", musician_id: "", members_count: 0, photo: "", facebook: "", instagram: "" });
                              setShowBandSuggestions(false);
                            }
                          }} 
                          variant="outline" 
                          className="w-full border-white/20"
                        >
                          Ajouter le groupe
                        </Button>
                      </div>
                      
                      {/* Liste des groupes */}
                      {selectedEvent.bands && selectedEvent.bands.length > 0 && (
                        <div className="space-y-2">
                          {selectedEvent.bands.map((band, i) => (
                            <div key={i} className="flex items-center justify-between p-3 bg-muted/30 rounded-lg">
                              <div className="flex-1">
                                <p className="font-medium flex flex-wrap items-center gap-2">{band.name}
                                  {band.id ? (
                                    <span className="text-xs bg-green-500/20 text-green-400 px-2 py-0.5 rounded-full" data-testid={`edit-band-linked-${i}`}>✓ Inscrit · planning</span>
                                  ) : (
                                    <button type="button" data-testid={`edit-band-relink-${i}`}
                                      className="text-xs px-2 py-0.5 rounded-full border border-white/20 hover:border-green-500/50"
                                      onClick={async () => {
                                        const m = await findRegistered(band.name);
                                        if (!m) { toast.error(`Aucun groupe inscrit nommé « ${band.name} »`); return; }
                                        setSelectedEvent({ ...selectedEvent, bands: selectedEvent.bands.map((b, idx) => idx === i ? { ...b, ...bandFromMatch(m), members_count: b.members_count || m.members_count } : b) });
                                        toast.success(`Rattaché à « ${m.name} » : pensez à enregistrer`);
                                      }}>🔗 Rattacher au groupe inscrit</button>
                                  )}
                                </p>
                                {band.members_count && (
                                  <span className="text-sm text-muted-foreground">
                                    {band.members_count} membre{band.members_count > 1 ? 's' : ''}
                                  </span>
                                )}
                              </div>
                              <Button 
                                variant="ghost" 
                                size="sm" 
                                onClick={() => {
                                  setSelectedEvent({ 
                                    ...selectedEvent, 
                                    bands: selectedEvent.bands.filter((_, idx) => idx !== i) 
                                  });
                                }}
                              >
                                <X className="w-4 h-4" />
                              </Button>
                            </div>
                          ))}
                        </div>
                      )}
                      
                      {/* Total des musiciens */}
                      {selectedEvent.bands && selectedEvent.bands.length > 0 && (
                        <div className="p-3 bg-primary/10 border border-primary/20 rounded-lg">
                          <p className="text-sm font-semibold text-primary">
                            Total : {selectedEvent.bands.reduce((sum, band) => sum + (band.members_count || 0), 0)} musicien{selectedEvent.bands.reduce((sum, band) => sum + (band.members_count || 0), 0) > 1 ? 's' : ''}
                          </p>
                        </div>
                      )}
                    </div>
                  ) : (
                    // Mode lecture seule : affichage simple
                    selectedEvent.bands && selectedEvent.bands.length > 0 && (
                      <div className="space-y-2">
                        {selectedEvent.bands.map((band, i) => (
                          <div key={i} className="p-3 bg-muted/30 rounded-lg flex justify-between items-center">
                            <p className="font-medium">{band.name}</p>
                            {band.members_count && (
                              <span className="text-sm text-muted-foreground">
                                {band.members_count} membre{band.members_count > 1 ? 's' : ''}
                              </span>
                            )}
                          </div>
                        ))}
                        <div className="p-3 bg-primary/10 border border-primary/20 rounded-lg mt-2">
                          <p className="text-sm font-semibold text-primary">
                            Total : {selectedEvent.bands.reduce((sum, band) => sum + (band.members_count || 0), 0)} musicien{selectedEvent.bands.reduce((sum, band) => sum + (band.members_count || 0), 0) > 1 ? 's' : ''}
                          </p>
                          {(selectedEvent.bands.reduce((sum, band) => sum + (band.members_count || 0), 0) + (selectedEvent.participants_count || 0)) > 0 && (
                            <p className="text-sm font-semibold text-green-400 mt-2">
                              {selectedEvent.bands.reduce((sum, band) => sum + (band.members_count || 0), 0) + (selectedEvent.participants_count || 0)} : minimum de personnes étrangères à l'établissement (groupes + participants)
                            </p>
                          )}
                        </div>
                      </div>
                    )
                  )}
                </div>
              </>
            )}

            {/* Champs spécifiques au Bœuf */}
            {['karaoke', 'spectacle'].includes(selectedEventType) && (isEditing ? (
              <JamOrganizerField form={selectedEvent} setForm={setSelectedEvent} kind={selectedEventType} />
            ) : selectedEvent.organizer_type === "host" && selectedEvent.jam_host_name ? (
              <p className="text-sm text-amber-300" data-testid="event-host-organizer">{selectedEventType === 'spectacle' ? '🎭 Joué par' : '🎤 Animé par'} <strong>{selectedEvent.jam_host_name}</strong></p>
            ) : null)}
            {selectedEventType === 'jam' && (
              <>
                {isEditing ? (
                  <JamOrganizerField form={selectedEvent} setForm={setSelectedEvent} />
                ) : (
                  <p className="text-sm" data-testid="event-jam-organizer">
                    {selectedEvent.organizer_type === "host" && selectedEvent.jam_host_name
                      ? <span className="text-amber-300">🎤 Animé par <strong>{selectedEvent.jam_host_name}</strong></span>
                      : <span className="text-muted-foreground">🏠 Organisé par l'établissement</span>}
                  </p>
                )}
                <div className="space-y-2">
                  <Label>Styles musicaux</Label>
                  <Input
                    value={selectedEvent.music_styles?.join(', ') || ''}
                    onChange={(e) => setSelectedEvent({ 
                      ...selectedEvent, 
                      music_styles: e.target.value.split(',').map(s => s.trim()) 
                    })}
                    placeholder="Rock, Jazz, Blues..."
                    className="bg-black/20 border-white/10"
                    disabled={!isEditing}
                  />
                </div>

                <div className="space-y-2">
                  <Label>Règles</Label>
                  <Textarea
                    value={selectedEvent.rules || ''}
                    onChange={(e) => setSelectedEvent({ ...selectedEvent, rules: e.target.value })}
                    className="bg-black/20 border-white/10"
                    rows={3}
                    disabled={!isEditing}
                  />
                </div>

                <div className="space-y-2">
                  <Label>Informations supplémentaires</Label>
                  <Textarea
                    value={selectedEvent.additional_info || ''}
                    onChange={(e) => setSelectedEvent({ ...selectedEvent, additional_info: e.target.value })}
                    className="bg-black/20 border-white/10"
                    rows={2}
                    disabled={!isEditing}
                  />
                </div>

                <div className="flex items-center gap-4">
                  <div className="flex items-center gap-2">
                    <Switch
                      checked={selectedEvent.has_instruments || false}
                      onCheckedChange={(checked) => setSelectedEvent({ ...selectedEvent, has_instruments: checked })}
                      disabled={!isEditing}
                    />
                    <Label>Instruments sur place</Label>
                  </div>
                  <div className="flex items-center gap-2">
                    <Switch
                      checked={selectedEvent.has_pa_system || false}
                      onCheckedChange={(checked) => setSelectedEvent({ ...selectedEvent, has_pa_system: checked })}
                      disabled={!isEditing}
                    />
                    <Label>Sonorisation</Label>
                  </div>
                </div>
              </>
            )}

            {/* Section Facture - Pour tous les types d'événements sauf 'application' */}
            {selectedEventType !== 'application' && (
              <div className="space-y-2 pt-4 border-t border-white/10">
                <Label>Facture</Label>
                
                {selectedEvent.invoice_file ? (
                  <div className="flex items-center gap-3 p-4 bg-green-500/10 border border-green-500/30 rounded-lg">
                    <Check className="w-5 h-5 text-green-500" />
                    <div className="flex-1">
                      <p className="text-sm font-medium text-green-400">Facture jointe</p>
                      <p className="text-xs text-muted-foreground mt-1">
                        {selectedEvent.invoice_file}
                      </p>
                    </div>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => downloadSingleInvoice(selectedEvent.invoice_file)}
                      className="border-green-500/30"
                    >
                      <FileText className="w-4 h-4 mr-2" />
                      Voir
                    </Button>
                    {isEditing && (
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={async () => {
                          if (window.confirm("Supprimer la facture actuelle ?")) {
                            try {
                              const endpoint = selectedEventType === 'jam' ? 'jams' : 
                                              selectedEventType === 'concert' ? 'concerts' :
                                              selectedEventType === 'karaoke' ? 'karaoke' : 'spectacle';
                              
                              await axios.delete(
                                `${API}/${endpoint}/${selectedEvent.id}/invoice`,
                                { headers: { Authorization: `Bearer ${token}` } }
                              );
                              
                              setSelectedEvent({ ...selectedEvent, invoice_file: null });
                              
                              // Update local events list
                              const updateInvoice = (events) => 
                                events.map(e => 
                                  e.id === selectedEvent.id 
                                    ? { ...e, invoice_file: null }
                                    : e
                                );
                              
                              if (selectedEventType === 'jam') setJams(updateInvoice);
                              else if (selectedEventType === 'concert') setConcerts(updateInvoice);
                              else if (selectedEventType === 'karaoke') setKaraokes(updateInvoice);
                              else if (selectedEventType === 'spectacle') setSpectacles(updateInvoice);
                              
                              toast.success("Facture supprimée !");
                            } catch (error) {
                              toast.error("Erreur lors de la suppression");
                            }
                          }
                        }}
                        className="text-red-400 hover:text-red-300"
                      >
                        <X className="w-4 h-4" />
                      </Button>
                    )}
                  </div>
                ) : (
                  <div className="p-4 bg-muted/20 border border-white/10 rounded-lg">
                    {isEditing ? (
                      <div>
                        {/* Hidden input for file selection */}
                        <input
                          id="modal-file-input"
                          type="file"
                          accept=".pdf,.png,.jpg,.jpeg,.gif,.webp,image/*"
                          className="hidden"
                          onChange={async (e) => {
                            const file = e.target.files?.[0];
                            if (!file) return;
                            
                            if (file.size > 10 * 1024 * 1024) {
                              toast.error("Fichier trop volumineux (max 10MB)");
                              return;
                            }
                            
                            try {
                              const formData = new FormData();
                              formData.append('file', file);
                              
                              const endpoint = selectedEventType === 'jam' ? 'jams' : 
                                              selectedEventType === 'concert' ? 'concerts' :
                                              selectedEventType === 'karaoke' ? 'karaoke' : 'spectacle';
                              
                              const response = await axios.post(
                                `${API}/${endpoint}/${selectedEvent.id}/invoice`,
                                formData,
                                { 
                                  headers: { 
                                    Authorization: `Bearer ${token}`,
                                    'Content-Type': 'multipart/form-data'
                                  } 
                                }
                              );
                              
                              setSelectedEvent({ ...selectedEvent, invoice_file: response.data.filename });
                              
                              // Update local events list
                              const updateInvoice = (events) => 
                                events.map(ev => 
                                  ev.id === selectedEvent.id 
                                    ? { ...ev, invoice_file: response.data.filename }
                                    : ev
                                );
                              
                              if (selectedEventType === 'jam') setJams(updateInvoice);
                              else if (selectedEventType === 'concert') setConcerts(updateInvoice);
                              else if (selectedEventType === 'karaoke') setKaraokes(updateInvoice);
                              else if (selectedEventType === 'spectacle') setSpectacles(updateInvoice);
                              
                              toast.success("Facture ajoutée !");
                              e.target.value = '';
                            } catch (error) {
                              toast.error("Erreur lors de l'upload");
                              console.error(error);
                            }
                          }}
                        />
                        
                        {/* Hidden input for camera capture */}
                        <input
                          id="modal-camera-input"
                          type="file"
                          accept="image/*"
                          capture="environment"
                          className="hidden"
                          onChange={async (e) => {
                            const file = e.target.files?.[0];
                            if (!file) return;
                            
                            if (file.size > 10 * 1024 * 1024) {
                              toast.error("Fichier trop volumineux (max 10MB)");
                              return;
                            }
                            
                            try {
                              const formData = new FormData();
                              formData.append('file', file);
                              
                              const endpoint = selectedEventType === 'jam' ? 'jams' : 
                                              selectedEventType === 'concert' ? 'concerts' :
                                              selectedEventType === 'karaoke' ? 'karaoke' : 'spectacle';
                              
                              const response = await axios.post(
                                `${API}/${endpoint}/${selectedEvent.id}/invoice`,
                                formData,
                                { 
                                  headers: { 
                                    Authorization: `Bearer ${token}`,
                                    'Content-Type': 'multipart/form-data'
                                  } 
                                }
                              );
                              
                              setSelectedEvent({ ...selectedEvent, invoice_file: response.data.filename });
                              
                              // Update local events list
                              const updateInvoice = (events) => 
                                events.map(ev => 
                                  ev.id === selectedEvent.id 
                                    ? { ...ev, invoice_file: response.data.filename }
                                    : ev
                                );
                              
                              if (selectedEventType === 'jam') setJams(updateInvoice);
                              else if (selectedEventType === 'concert') setConcerts(updateInvoice);
                              else if (selectedEventType === 'karaoke') setKaraokes(updateInvoice);
                              else if (selectedEventType === 'spectacle') setSpectacles(updateInvoice);
                              
                              toast.success("Photo ajoutée !");
                              e.target.value = '';
                            } catch (error) {
                              toast.error("Erreur lors de l'upload");
                              console.error(error);
                            }
                          }}
                        />
                        
                        <div className="flex flex-col items-center gap-3 py-6">
                          <Paperclip className="w-8 h-8 text-muted-foreground" />
                          <div className="text-center">
                            <p className="text-sm font-medium">Cliquez pour joindre une facture</p>
                            <p className="text-xs text-muted-foreground mt-1">
                              PDF, PNG, JPG (max 10MB)
                            </p>
                          </div>
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button size="sm" className="mt-2">
                                <Upload className="w-4 h-4 mr-2" />
                                Choisir un fichier
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="center" className="bg-background border-white/10">
                              <DropdownMenuItem 
                                onSelect={(e) => {
                                  e.preventDefault();
                                  setTimeout(() => {
                                    const input = document.getElementById('modal-camera-input');
                                    if (input) {
                                      input.click();
                                    } else {
                                      toast.error("Input caméra introuvable");
                                    }
                                  }, 100);
                                }}
                                className="cursor-pointer"
                              >
                                <Camera className="w-4 h-4 mr-2" />
                                Prendre une photo
                              </DropdownMenuItem>
                              <DropdownMenuItem 
                                onSelect={(e) => {
                                  e.preventDefault();
                                  setTimeout(() => {
                                    const input = document.getElementById('modal-file-input');
                                    if (input) {
                                      input.click();
                                    } else {
                                      toast.error("Input fichier introuvable");
                                    }
                                  }, 100);
                                }}
                                className="cursor-pointer"
                              >
                                <Upload className="w-4 h-4 mr-2" />
                                Choisir un fichier
                              </DropdownMenuItem>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </div>
                      </div>
                    ) : (
                      <div className="text-center py-4 text-muted-foreground">
                        <FileText className="w-8 h-8 mx-auto mb-2 opacity-50" />
                        <p className="text-sm">Aucune facture jointe</p>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            {/* NOTE: Le reste du contenu (Karaoke, Spectacle, Slot, Applications, etc.) 
                       sera ajouté dans la prochaine partie pour ne pas dépasser la limite de tokens */}
            
            {/* Boutons d'action */}
            <div className="flex gap-2 mt-6">
              {!isEditing && selectedEventType !== 'application' && (
                <>
                  <Button
                    variant="outline"
                    className="flex-1"
                    onClick={() => setIsEditing(true)}
                  >
                    <Music className="w-4 h-4 mr-2" />
                    Modifier
                  </Button>
                  <Button
                    variant="destructive"
                    onClick={() => handleDeleteEvent(selectedEvent.id, selectedEventType)}
                  >
                    <Trash2 className="w-4 h-4 mr-2" />
                    Supprimer
                  </Button>
                </>
              )}

              {isEditing && (
                <>
                  <Button
                    variant="outline"
                    className="flex-1"
                    onClick={() => {
                      setIsEditing(false);
                      handleClose(false);
                    }}
                  >
                    Annuler
                  </Button>
                  <Button
                    className="flex-1"
                    onClick={() => handleSaveEvent(selectedEventType)}
                  >
                    Enregistrer
                  </Button>
                </>
              )}
            </div>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
}
