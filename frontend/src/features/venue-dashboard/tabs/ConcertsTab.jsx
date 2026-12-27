import { PaymentQuickButton } from "../components/PaymentQuickButton";
import { RegisteredSuggestion } from "../components/RegisteredSuggestion";
import { StyleChips } from "../components/StyleChips";
import { InstrumentChips } from "../components/InstrumentChips";
import { GusoAssistant } from '../../../components/guso/GusoAssistant';
import { useState, useEffect } from "react";
import { TechSheetRequestButton } from "../../../components/TechSheetRequestButton";
import axios from "axios";
import { Button } from "../../../components/ui/button";
import { Plus, Edit, Trash2, Calendar, MapPin, Clock, Music, Users, Euro, X, Search } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "../../../components/ui/dialog";
import { Label } from "../../../components/ui/label";
import { Input } from "../../../components/ui/input";
import { Textarea } from "../../../components/ui/textarea";
import { Switch } from "../../../components/ui/switch";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../../components/ui/select";
import TimeSelect from "../../../components/TimeSelect";
import NoAutocompleteInput from "../../../components/NoAutocompleteInput";
import { PlateauPicker } from "./PlateauPicker";
import { sortEventsUpcomingFirst, isEventPast, pastEventCardClass } from "../../../utils/eventUtils";

const API = process.env.REACT_APP_BACKEND_URL;

export default function ConcertsTab({
  concerts,
  showConcertDialog,
  setShowConcertDialog,
  concertForm,
  setConcertForm,
  handleCreateConcert,
  handleEditEvent,
  handleDeleteEvent,
  // Nouvelles props pour la gestion des groupes
  searchBandQuery,
  setSearchBandQuery,
  searchedBands,
  loadingBands,
  manualBandName,
  setManualBandName,
  addBandFromDB,
  addManualBand,
  removeBandFromConcert
}) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="font-heading font-semibold text-xl">Concerts</h2>
        <Dialog open={showConcertDialog} onOpenChange={setShowConcertDialog}>
          <DialogTrigger asChild>
            <Button className="bg-primary hover:bg-primary/90 rounded-full gap-2">
              <Plus className="w-4 h-4" /> Nouveau concert
            </Button>
          </DialogTrigger>
          <DialogContent className="glassmorphism border-white/10 max-w-3xl max-h-[90vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle>Créer un concert</DialogTitle>
            </DialogHeader>
            <div className="space-y-6 mt-4">
              {/* Date & Heures */}
              <div className="grid grid-cols-3 gap-4">
                <div className="space-y-2">
                  <Label>Date *</Label>
                  <Input 
                    type="date" 
                    value={concertForm.date} 
                    onChange={(e) => setConcertForm({ ...concertForm, date: e.target.value })} 
                    className="bg-black/20 border-white/10"
                  />
                </div>
                <div className="space-y-2">
                  <Label>Heure début</Label>
                  <TimeSelect
                    value={concertForm.start_time}
                    onChange={(value) => setConcertForm({ ...concertForm, start_time: value })}
                    placeholder="Heure de début"
                  />
                </div>
                <div className="space-y-2">
                  <Label>Heure fin</Label>
                  <TimeSelect
                    value={concertForm.end_time}
                    onChange={(value) => setConcertForm({ ...concertForm, end_time: value })}
                    placeholder="Heure de fin"
                  />
                </div>
              </div>

              {/* Titre & Description */}
              <div className="space-y-2">
                <Label>Titre</Label>
                <Input 
                  value={concertForm.title} 
                  onChange={(e) => setConcertForm({ ...concertForm, title: e.target.value })} 
                  className="bg-black/20 border-white/10"
                  placeholder="Soirée Rock"
                />
              </div>
              <div className="space-y-2">
                <Label>Description</Label>
                <Textarea 
                  value={concertForm.description} 
                  onChange={(e) => setConcertForm({ ...concertForm, description: e.target.value })} 
                  className="bg-black/20 border-white/10" 
                  rows={3}
                  placeholder="Décrivez le concert..."
                />
              </div>

              {/* Prix & Styles musicaux */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Prix d'entrée</Label>
                  <Input 
                    value={concertForm.price} 
                    onChange={(e) => setConcertForm({ ...concertForm, price: e.target.value })} 
                    className="bg-black/20 border-white/10"
                    placeholder="ex: 10€, Gratuit, PAF"
                  />
                </div>
              </div>
              <div className="space-y-2">
                <Label>Styles musicaux</Label>
                <StyleChips value={concertForm.music_styles || []} onChange={(v) => setConcertForm({ ...concertForm, music_styles: v })} testId="concert-style-chips" />
              </div>
              <div className="space-y-2">
                <Label>Instruments / matériel déjà sur place</Label>
                <InstrumentChips value={concertForm.instruments_available || []} onChange={(v) => setConcertForm({ ...concertForm, instruments_available: v })} testId="concert-instrument-chips" />
              </div>

              {/* Option Plateau (plusieurs groupes) */}
              <div className="flex items-center justify-between p-4 bg-purple-500/10 border border-purple-500/20 rounded-xl">
                <div className="space-y-1">
                  <Label className="text-base font-medium text-purple-400">🎭 Concert plateau (plusieurs groupes)</Label>
                  <p className="text-sm text-muted-foreground">
                    Activez cette option si vous souhaitez programmer plusieurs groupes sur scène
                  </p>
                </div>
                <Switch
                  data-testid="concert-plateau-switch"
                  checked={concertForm.is_plateau || false}
                  onCheckedChange={(checked) => {
                    // Si on désactive le plateau et qu'il y a plus d'1 groupe, garder seulement le premier
                    if (!checked && concertForm.plateau_id) {
                      setConcertForm({ ...concertForm, is_plateau: false, plateau_id: null, plateau_title: null, bands: [] });
                    } else if (!checked && concertForm.bands && concertForm.bands.length > 1) {
                      setConcertForm({ 
                        ...concertForm, 
                        is_plateau: checked,
                        bands: [concertForm.bands[0]] // Garder seulement le premier groupe
                      });
                    } else {
                      setConcertForm({ ...concertForm, is_plateau: checked });
                    }
                  }}
                />
              </div>

              {/* Groupes/Artistes */}
              <div className="space-y-3 p-4 border-2 border-purple-500/20 rounded-xl">
                <div className="flex items-center justify-between">
                  <Label className="font-medium text-purple-400">🎸 Groupes / Artistes</Label>
                  {!concertForm.is_plateau && (
                    <span className="text-xs bg-orange-500/20 text-orange-400 px-3 py-1 rounded-full">
                      Concert solo : 1 groupe maximum
                    </span>
                  )}
                  {concertForm.is_plateau && (
                    <span className="text-xs bg-green-500/20 text-green-400 px-3 py-1 rounded-full">
                      Plateau : Plusieurs groupes autorisés
                    </span>
                  )}
                </div>
                
                {concertForm.is_plateau && (
                  <PlateauPicker concertForm={concertForm} setConcertForm={setConcertForm} />
                )}

                {/* Liste des groupes ajoutés */}
                {concertForm && Array.isArray(concertForm.bands) && concertForm.bands.length > 0 && (
                  <div className="space-y-2">
                    {concertForm.bands.map((band, index) => (
                      <div key={`band-${index}-${band.name}`} className="flex items-center justify-between p-3 bg-black/30 rounded-lg">
                        <div className="flex items-center gap-2">
                          <Music className="w-4 h-4 text-purple-400" />
                          <span className="font-medium">{band.name}</span>
                          {band.id || band.musician_id ? (
                            <span className="text-xs bg-green-500/20 text-green-400 px-2 py-0.5 rounded-full" data-testid={`concert-band-linked-${index}`}>
                              ✓ Inscrit · ajouté à son planning
                            </span>
                          ) : (
                            <span className="text-xs bg-gray-500/20 text-gray-400 px-2 py-0.5 rounded-full">
                              Non inscrit
                            </span>
                          )}
                        </div>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => removeBandFromConcert(index)}
                          className="h-8 w-8 p-0 hover:bg-red-500/20"
                        >
                          <X className="w-4 h-4 text-red-400" />
                        </Button>
                      </div>
                    ))}
                  </div>
                )}

                {/* Recherche dans la BDD */}
                <div className="space-y-2">
                  <Label className="text-sm">Rechercher un groupe inscrit</Label>
                  <p className="text-xs text-muted-foreground">Choisissez le groupe dans la liste : le concert apparaîtra automatiquement dans son planning et ses membres seront prévenus.</p>
                  <NoAutocompleteInput
                    value={searchBandQuery}
                    onChange={(e) => setSearchBandQuery(e.target.value)}
                    placeholder="Nom du groupe..."
                    loading={loadingBands}
                  />
                  
                  {/* Résultats de la recherche */}
                  {searchedBands.length > 0 && (
                    <div className="max-h-40 overflow-y-auto bg-black/40 rounded-lg border border-white/10">
                      {searchedBands.map((band, idx) => (
                        <button
                          type="button"
                          data-testid={`concert-band-result-${idx}`}
                          key={`${band.id || band.name}-${idx}`}
                          onClick={() => addBandFromDB(band)}
                          className="w-full text-left px-3 py-2 hover:bg-white/5 flex items-center justify-between transition-colors"
                        >
                          <div className="flex items-center gap-2">
                            <Music className="w-4 h-4 text-purple-400" />
                            <span>{band.name}</span>
                          </div>
                          <div className="flex items-center gap-2 text-xs text-muted-foreground">
                            {band.city && <span>{band.city}{band.department ? ` (${band.department})` : ''}</span>}
                            {band.members_count && <span>• {band.members_count} membres</span>}
                            {band.musician_name && <span>• {band.musician_name}</span>}
                          </div>
                        </button>
                      ))}
                    </div>
                  )}
                </div>

                {/* Ajout manuel */}
                <div className="space-y-2 pt-3 border-t border-white/10">
                  <Label className="text-sm">Ou ajouter un groupe non inscrit <span className="text-xs text-muted-foreground">(n'apparaîtra dans aucun planning)</span></Label>
                  <div className="flex gap-2">
                    <Input
                      value={manualBandName}
                      onChange={(e) => setManualBandName(e.target.value)}
                      placeholder="Nom du groupe..."
                      className="bg-black/20 border-white/10"
                      onKeyDown={(e) => {
                        if (e.key === 'Enter') {
                          e.preventDefault();
                          addManualBand();
                        }
                      }}
                    />
                    <Button
                      onClick={addManualBand}
                      variant="outline"
                      className="rounded-full"
                      disabled={!manualBandName.trim()}
                    >
                      <Plus className="w-4 h-4" />
                    </Button>
                  </div>
                  <RegisteredSuggestion name={manualBandName} testId="concert-manual-suggestion"
                    onLink={(m) => { addBandFromDB(m); setManualBandName(""); }} />
                </div>
              </div>

              {/* GUSO */}
              <div className="p-4 border-2 border-amber-500/20 rounded-xl space-y-4">
                <div className="flex items-center gap-2">
                  <Switch
                    checked={concertForm.is_guso || concertForm.payment_method === 'guso'}
                    onCheckedChange={(checked) => setConcertForm({ 
                      ...concertForm, 
                      is_guso: checked,
                      payment_method: checked ? 'guso' : ''
                    })}
                  />
                  <Label className="font-medium text-amber-400">📋 Concert avec contrat GUSO</Label>
                </div>

                {(concertForm.is_guso || concertForm.payment_method === 'guso') && (
                  <div className="pl-8 space-y-3">
                    <div className="space-y-2">
                      <Label>Type de cachet</Label>
                      <Select 
                        value={concertForm.cachet_type} 
                        onValueChange={(value) => setConcertForm({ ...concertForm, cachet_type: value })}
                      >
                        <SelectTrigger className="bg-black/20 border-white/10">
                          <SelectValue placeholder="Sélectionner" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="isolé">Cachet isolé</SelectItem>
                          <SelectItem value="groupé">Cachet groupé</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label>Type de contrat</Label>
                      <Select 
                        value={concertForm.guso_contract_type} 
                        onValueChange={(value) => setConcertForm({ ...concertForm, guso_contract_type: value })}
                      >
                        <SelectTrigger className="bg-black/20 border-white/10">
                          <SelectValue placeholder="Sélectionner" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="CDDU">CDDU</SelectItem>
                          <SelectItem value="CDD">CDD</SelectItem>
                          <SelectItem value="autre">Autre</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    <div className="space-y-2">
                      <Label>Mode de paiement *</Label>
                      <Select 
                        value={concertForm.payment_mode || ''} 
                        onValueChange={(value) => setConcertForm({ ...concertForm, payment_mode: value })}
                      >
                        <SelectTrigger className="bg-black/20 border-white/10">
                          <SelectValue placeholder="Sélectionner" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="especes">💵 Espèces</SelectItem>
                          <SelectItem value="cheque">📝 Chèque</SelectItem>
                          <SelectItem value="virement">🏦 Virement</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  </div>
                )}
              </div>

              {/* Facture */}
              <div className="p-4 border-2 border-cyan-500/20 rounded-xl space-y-4">
                <div className="flex items-center gap-2">
                  <Switch
                    checked={concertForm.invoice_required || false}
                    onCheckedChange={(checked) => setConcertForm({ 
                      ...concertForm, 
                      invoice_required: checked,
                      payment_method: checked ? 'facture' : (concertForm.payment_method === 'facture' ? null : concertForm.payment_method),
                      payment_status: checked ? (concertForm.payment_status || 'pending') : undefined
                    })}
                  />
                  <Label className="font-medium text-cyan-400">📄 Facture requise</Label>
                </div>

                {concertForm.invoice_required && (
                  <div className="pl-8 space-y-3">
                    <div className="space-y-2">
                      <Label>Statut de paiement</Label>
                      <Select 
                        value={concertForm.payment_status || 'pending'} 
                        onValueChange={(value) => setConcertForm({ ...concertForm, payment_status: value })}
                      >
                        <SelectTrigger className="bg-black/20 border-white/10">
                          <SelectValue placeholder="Sélectionner" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="pending">⏳ En attente</SelectItem>
                          <SelectItem value="paid">✅ Payé</SelectItem>
                          <SelectItem value="partial">🔄 Partiel</SelectItem>
                          <SelectItem value="cancelled">❌ Annulé</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                    
                    <div className="space-y-2">
                      <Label>Montant (optionnel)</Label>
                      <Input
                        type="number"
                        min="0"
                        step="0.01"
                        value={concertForm.amount || ''}
                        onChange={(e) => setConcertForm({ ...concertForm, amount: parseFloat(e.target.value) || 0 })}
                        className="bg-black/20 border-white/10"
                        placeholder="ex: 150.00"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label>Mode de paiement *</Label>
                      <Select 
                        value={concertForm.payment_mode || ''} 
                        onValueChange={(value) => setConcertForm({ ...concertForm, payment_mode: value })}
                      >
                        <SelectTrigger className="bg-black/20 border-white/10">
                          <SelectValue placeholder="Sélectionner" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="especes">💵 Espèces</SelectItem>
                          <SelectItem value="cheque">📝 Chèque</SelectItem>
                          <SelectItem value="virement">🏦 Virement</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    <div className="text-xs text-muted-foreground bg-black/20 p-3 rounded-lg">
                      💡 <strong>Note :</strong> Vous pourrez uploader la facture plus tard depuis l'onglet Comptabilité
                    </div>
                  </div>
                )}
              </div>

              {/* Promotion (concert gratuit) */}
              <div className="p-4 border-2 border-pink-500/20 rounded-xl space-y-4">
                <div className="flex items-center gap-2">
                  <Switch
                    checked={concertForm.payment_method === 'promotion'}
                    onCheckedChange={(checked) => setConcertForm({ 
                      ...concertForm, 
                      payment_method: checked ? 'promotion' : (concertForm.payment_method === 'promotion' ? null : concertForm.payment_method),
                      payment_mode: checked ? null : concertForm.payment_mode,
                      amount: checked ? 0 : concertForm.amount,
                      invoice_required: checked ? false : concertForm.invoice_required,
                      is_guso: checked ? false : concertForm.is_guso,
                    })}
                  />
                  <Label className="font-medium text-pink-400">🎁 Promotion (concert gratuit)</Label>
                </div>
                {concertForm.payment_method === 'promotion' && (
                  <div className="pl-8 text-xs text-muted-foreground bg-black/20 p-3 rounded-lg">
                    Aucun montant ni mode de paiement requis. L'événement sera affiché comme « Gratuit ».
                  </div>
                )}
              </div>

              {/* Restauration */}
              <div className="p-4 border-2 border-green-500/20 rounded-xl space-y-4">
                <div className="flex items-center gap-2">
                  <Switch
                    checked={concertForm.has_catering}
                    onCheckedChange={(checked) => setConcertForm({ ...concertForm, has_catering: checked })}
                  />
                  <Label className="font-medium text-green-400">🍽️ Restauration proposée</Label>
                </div>

                {concertForm.has_catering && (
                  <div className="pl-8 space-y-3">
                    <div className="space-y-2">
                      <Label>Nombre de boissons offertes</Label>
                      <Input
                        type="number"
                        min="0"
                        value={concertForm.catering_drinks}
                        onChange={(e) => setConcertForm({ ...concertForm, catering_drinks: parseInt(e.target.value) || 0 })}
                        className="bg-black/20 border-white/10"
                        placeholder="0"
                      />
                    </div>
                    <div className="flex items-center gap-2">
                      <Switch
                        checked={concertForm.catering_respect}
                        onCheckedChange={(checked) => setConcertForm({ ...concertForm, catering_respect: checked })}
                      />
                      <Label className="text-sm">Repas</Label>
                    </div>
                    <div className="flex items-center gap-2">
                      <Switch
                        checked={concertForm.catering_tbd}
                        onCheckedChange={(checked) => setConcertForm({ ...concertForm, catering_tbd: checked })}
                      />
                      <Label className="text-sm">À définir avec l'artiste</Label>
                    </div>
                  </div>
                )}
              </div>

              {/* Hébergement */}
              <div className="p-4 border-2 border-blue-500/20 rounded-xl space-y-4">
                <div className="flex items-center gap-2">
                  <Switch
                    checked={concertForm.has_accommodation}
                    onCheckedChange={(checked) => setConcertForm({ ...concertForm, has_accommodation: checked })}
                  />
                  <Label className="font-medium text-blue-400">🏠 Hébergement proposé</Label>
                </div>

                {concertForm.has_accommodation && (
                  <div className="pl-8 space-y-3">
                    <div className="space-y-2">
                      <Label>Capacité d'hébergement (personnes)</Label>
                      <Input
                        type="number"
                        min="0"
                        value={concertForm.accommodation_capacity}
                        onChange={(e) => setConcertForm({ ...concertForm, accommodation_capacity: parseInt(e.target.value) || 0 })}
                        className="bg-black/20 border-white/10"
                        placeholder="0"
                      />
                    </div>
                    <div className="flex items-center gap-2">
                      <Switch
                        checked={concertForm.accommodation_tbd}
                        onCheckedChange={(checked) => setConcertForm({ ...concertForm, accommodation_tbd: checked })}
                      />
                      <Label className="text-sm">À définir avec l'artiste</Label>
                    </div>
                  </div>
                )}
              </div>

              <Button 
                onClick={handleCreateConcert} 
                className="w-full bg-primary hover:bg-primary/90 rounded-full"
              >
                Créer le concert
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {concerts.length === 0 ? (
        <div className="glassmorphism rounded-2xl p-12 text-center">
          <Music className="w-16 h-16 mx-auto mb-4 opacity-50" />
          <h3 className="text-lg font-semibold mb-2">Aucun concert</h3>
          <p className="text-muted-foreground mb-4">Créez votre premier concert</p>
          <Button 
            onClick={() => setShowConcertDialog(true)}
            className="bg-primary hover:bg-primary/90 rounded-full"
          >
            <Plus className="w-4 h-4 mr-2" />
            Nouveau concert
          </Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {sortEventsUpcomingFirst(concerts).map((concert) => {
            const past = isEventPast(concert);
            return (
            <div key={concert.id} className={`glassmorphism rounded-xl p-4 hover:border-primary/50 transition-all ${past ? pastEventCardClass : ''}`}>
              {past && (
                <div className="inline-block mb-2 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-white/10 text-muted-foreground uppercase tracking-wide">
                  Terminé
                </div>
              )}
              <div className="flex items-start justify-between mb-3">
                <div className="flex-1">
                  <h3 className="font-semibold text-lg mb-1">{concert.title || 'Concert'}</h3>
                  {concert.plateau_id && (
                    <span className="inline-block mb-2 px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-500/20 text-amber-400 border border-amber-500/30" data-testid={`concert-plateau-badge-${concert.id}`}>
                      🎸 Plateau · {concert.plateau_title}
                    </span>
                  )}
                  <div className="space-y-1 text-sm text-muted-foreground">
                    <div className="flex items-center gap-2">
                      <Calendar className="w-4 h-4" />
                      <span>{new Date(concert.date).toLocaleDateString('fr-FR')}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Clock className="w-4 h-4" />
                      <span>{concert.start_time} - {concert.end_time}</span>
                    </div>
                    <div className="flex items-center gap-2 mt-2">
                      <Users className="w-4 h-4 text-primary" />
                      <span className="text-primary font-medium" data-testid={`concert-participants-count-${concert.id}`}>
                        {concert.participants_count || 0} participant{(concert.participants_count || 0) > 1 ? 's' : ''}
                      </span>
                    </div>
                    {concert.description && (
                      <p className="text-xs mt-2 line-clamp-2">{concert.description}</p>
                    )}
                    {(concert.bands || []).filter((b) => b.musician_id && (b.id || b.band_id)).map((b) => (
                      <div key={`ts-${b.id || b.band_id}`} className="mt-2">
                        <TechSheetRequestButton kind="concert" eventId={concert.id} performerRef={b.id || b.band_id} name={(b.name || '').trim()} />
                      </div>
                    ))}
                    {Object.entries(concert.band_confirmations || {}).map(([bid, st]) => {
                      const b = (concert.bands || []).find((x) => (x.id || x.band_id) === bid);
                      if (!b) return null;
                      return (
                        <p key={`conf-${bid}`} data-testid={`concert-band-confirmation-${concert.id}-${bid}`}
                          className={`mt-2 text-xs inline-flex mr-2 px-2 py-0.5 rounded-full ${st === 'confirmed' ? 'bg-green-500/20 text-green-300' : 'bg-amber-500/20 text-amber-200'}`}>
                          {st === 'confirmed' ? `✓ ${b.name} a confirmé` : `⏳ En attente de confirmation de ${b.name}`}
                        </p>
                      );
                    })}
                    {(concert.band_declines || []).slice(-3).map((d, i) => (
                      <div key={`dec-${i}`} className="mt-2 p-2 rounded-lg bg-red-500/10 border border-red-500/25 text-xs" data-testid={`concert-band-decline-${concert.id}-${i}`}>
                        <span className="text-red-300">❌ {d.name} a décliné</span>
                        <span className="text-muted-foreground"> — {{ indisponible: "indisponible à cette date", cachet: "cachet insuffisant", distance: "trop loin", autre: "autre raison" }[d.reason] || "motif non précisé"}</span>
                        {d.comment && <span className="block italic text-muted-foreground mt-0.5">« {d.comment} »</span>}
                      </div>
                    ))}
                    <GusoAssistant concert={concert} />
                  </div>
                </div>
              </div>
              <div className="flex flex-wrap gap-2 mt-3">
                <PaymentQuickButton event={concert} kind="concert" />
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleEditEvent(concert, 'concert')}
                  className="flex-1 rounded-full"
                >
                  <Edit className="w-3 h-3 mr-1" />
                  Éditer
                </Button>
                <Button
                  variant="destructive"
                  size="sm"
                  onClick={() => handleDeleteEvent(concert.id, 'concert')}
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
