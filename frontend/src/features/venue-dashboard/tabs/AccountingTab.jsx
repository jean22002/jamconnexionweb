import { useState } from "react";
import { Label } from "../../../components/ui/label";
import { Check, Clock, X, CreditCard, Download, FileText, Loader2, Upload } from "lucide-react";
import { Button } from "../../../components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../../components/ui/select";
import { toast } from "sonner";
import axios from "axios";
import { AccountingDisclaimer } from "../../../components/accounting/AccountingDisclaimer";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function AccountingTab({ 
  jams = [], 
  concerts = [], 
  karaokes = [], 
  spectacles = [],
  onViewEventDetails,
  token
}) {
  const [accountingFilters, setAccountingFilters] = useState({
    payment_method: 'all',
    payment_status: 'all',
    event_type: 'all'
  });

  // ZIP download states
  const [downloadingZip, setDownloadingZip] = useState(false);
  const [uploadingId, setUploadingId] = useState(null);

  // Build 327g — déposer / remplacer la facture directement depuis la carte
  const uploadInvoice = async (event, file) => {
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) { toast.error("Fichier trop lourd (5 Mo max)"); return; }
    const fd = new FormData();
    fd.append("file", file);
    fd.append("event_id", event.id);
    fd.append("event_type", getEventType(event));
    setUploadingId(event.id);
    try {
      await axios.post(`${API}/accounting/upload-invoice`, fd, { headers: { Authorization: `Bearer ${token}` } });
      toast.success("Facture enregistrée");
      window.dispatchEvent(new Event("venue-events-refresh"));
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Envoi de la facture impossible");
    } finally { setUploadingId(null); }
  };
  const [zipEventType, setZipEventType] = useState('all');
  const [zipPaymentStatus, setZipPaymentStatus] = useState('all');
  const [zipPaymentMethod, setZipPaymentMethod] = useState('all');
  const [usePeriod, setUsePeriod] = useState(false);
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  // Download invoices ZIP
  const downloadInvoicesZip = async () => {
    try {
      setDownloadingZip(true);
      
      const params = {
        event_type: zipEventType,
        payment_status: zipPaymentStatus,
        payment_method: zipPaymentMethod
      };
      
      if (usePeriod && startDate && endDate) {
        params.start_date = startDate;
        params.end_date = endDate;
      } else {
        params.year = new Date().getFullYear();
      }
      
      const response = await axios.get(`${API}/venues/me/accounting/invoices/download`, {
        params,
        headers: { Authorization: `Bearer ${token}` },
        responseType: 'blob'
      });
      
      // Download file
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `factures_${zipEventType}_${zipPaymentStatus}.zip`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      
      toast.success('Factures téléchargées avec succès');
    } catch (error) {
      console.error('Error downloading invoices:', error);
      if (error.response?.status === 404) {
        toast.error('Aucune facture trouvée pour ce filtre');
      } else {
        toast.error('Erreur lors du téléchargement des factures');
      }
    } finally {
      setDownloadingZip(false);
    }
  };

  // Combine all events and filter to past events only (to match Historique tab)
  const today = new Date().toISOString().split('T')[0];
  const allEvents = [...jams, ...concerts, ...karaokes, ...spectacles]
    .filter(event => event.date && event.date <= today); // Only past and today's events

  // Filter events
  const filteredEvents = allEvents.filter(event => {
    if (accountingFilters.payment_method !== 'all' && event.payment_method !== accountingFilters.payment_method) {
      return false;
    }
    if (accountingFilters.payment_status !== 'all' && event.payment_status !== accountingFilters.payment_status) {
      return false;
    }
    if (accountingFilters.event_type !== 'all') {
      const eventType = event.type || 
        (jams.includes(event) ? 'jam' : 
         concerts.includes(event) ? 'concert' : 
         karaokes.includes(event) ? 'karaoke' : 'spectacle');
      if (eventType !== accountingFilters.event_type) {
        return false;
      }
    }
    return true;
  });

  // Calculate statistics
  const paidEvents = allEvents.filter(e => e.payment_status === 'paid');
  const paidTotal = paidEvents.reduce((sum, e) => sum + (parseFloat(e.amount) || 0), 0);

  const pendingEvents = allEvents.filter(e => e.payment_status === 'pending');
  const pendingTotal = pendingEvents.reduce((sum, e) => sum + (parseFloat(e.amount) || 0), 0);

  const cancelledEvents = allEvents.filter(e => e.payment_status === 'cancelled');
  const cancelledTotal = cancelledEvents.reduce((sum, e) => sum + (parseFloat(e.amount) || 0), 0);

  const allEventsWithAmount = allEvents;
  const totalAmount = allEventsWithAmount.reduce((sum, e) => sum + (parseFloat(e.amount) || 0), 0);

  const getEventTypeLabel = (event) => {
    if (jams.includes(event)) return 'Bœuf';
    if (concerts.includes(event)) return 'Concert';
    if (karaokes.includes(event)) return 'Karaoké';
    if (spectacles.includes(event)) return 'Spectacle';
    return 'Événement';
  };

  const getEventType = (event) => {
    // Use event.type if available, otherwise fallback to includes check
    if (event.type) return event.type;
    if (jams.includes(event)) return 'jam';
    if (concerts.includes(event)) return 'concert';
    if (karaokes.includes(event)) return 'karaoke';
    if (spectacles.includes(event)) return 'spectacle';
    return 'concert'; // Default fallback
  };

  const getPaymentMethodLabel = (method) => {
    const labels = {
      'guso': 'GUSO',
      'facture': 'Facture',
      'especes': 'Espèces',
      'virement': 'Virement',
      'cheque': 'Chèque',
      'promotion': 'Promotion'
    };
    return labels[method] || method;
  };

  const getPaymentStatusColor = (status) => {
    const colors = {
      'paid': 'text-green-500',
      'pending': 'text-orange-500',
      'cancelled': 'text-red-500'
    };
    return colors[status] || 'text-muted-foreground';
  };

  const getPaymentStatusLabel = (status) => {
    const labels = {
      'paid': 'Payé',
      'pending': 'En attente',
      'cancelled': 'Annulé'
    };
    return labels[status] || status;
  };

  // Export to CSV
  const exportToCSV = () => {
    if (filteredEvents.length === 0) return;
    
    const headers = ['Type', 'Titre', 'Date', 'Méthode de paiement', 'Montant', 'Statut'];
    const csvData = filteredEvents.map(event => [
      getEventTypeLabel(event),
      event.title || event.name || 'Sans titre',
      event.date || '',
      getPaymentMethodLabel(event.payment_method || ''),
      event.amount ? parseFloat(event.amount).toFixed(2) : '0.00',
      getPaymentStatusLabel(event.payment_status || '')
    ]);
    
    const csvContent = [
      headers.join(','),
      ...csvData.map(row => row.map(cell => `"${cell}"`).join(','))
    ].join('\n');
    
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    link.setAttribute('href', url);
    link.setAttribute('download', `comptabilite_${new Date().toISOString().split('T')[0]}.csv`);
    link.style.visibility = 'hidden';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  // Download single invoice
  const downloadSingleInvoice = async (event) => {
    if (!event.invoice_file) {
      toast.error("Aucune facture jointe à cet événement");
      return;
    }
    
    try {
      const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
      const invoiceUrl = (String(event.invoice_file).startsWith("/api/files/") ? `${process.env.REACT_APP_BACKEND_URL}${event.invoice_file}?token=${localStorage.getItem("token")}` : `${API}/invoices/${event.invoice_file}`); // Build 279 — factures protégées /api/files
      window.open(invoiceUrl, '_blank');
      toast.success("Facture ouverte");
    } catch (error) {
      toast.error("Erreur lors de l'ouverture de la facture");
      console.error('Error opening invoice:', error);
    }
  };

  return (
    <div className="glassmorphism rounded-2xl p-6">
      <AccountingDisclaimer className="mb-6" />
      {/* Header */}
      <div className="mb-6">
        <h2 className="font-heading font-semibold text-xl mb-2 flex items-center gap-2">
          <FileText className="w-6 h-6 text-primary" />
          💰 Comptabilité
        </h2>
        <p className="text-muted-foreground text-sm">
          Suivez tous vos paiements pour les événements
        </p>
      </div>

      {/* Statistiques rapides */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
        <div className="p-4 bg-green-500/10 rounded-xl border border-green-500/30">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-muted-foreground">Payé</span>
            <Check className="w-4 h-4 text-green-500" />
          </div>
          <p className="text-2xl font-bold text-green-500">
            {paidTotal.toFixed(2)} €
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {paidEvents.length} événement(s)
          </p>
        </div>

        <div className="p-4 bg-orange-500/10 rounded-xl border border-orange-500/30">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-muted-foreground">En attente</span>
            <Clock className="w-4 h-4 text-orange-500" />
          </div>
          <p className="text-2xl font-bold text-orange-500">
            {pendingTotal.toFixed(2)} €
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {pendingEvents.length} événement(s)
          </p>
        </div>

        <div className="p-4 bg-red-500/10 rounded-xl border border-red-500/30">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-muted-foreground">Annulé</span>
            <X className="w-4 h-4 text-red-500" />
          </div>
          <p className="text-2xl font-bold text-red-500">
            {cancelledTotal.toFixed(2)} €
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {cancelledEvents.length} événement(s)
          </p>
        </div>

        <div className="p-4 bg-primary/10 rounded-xl border border-primary/30">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm text-muted-foreground">Total</span>
            <CreditCard className="w-4 h-4 text-primary" />
          </div>
          <p className="text-2xl font-bold text-primary">
            {totalAmount.toFixed(2)} €
          </p>
          <p className="text-xs text-muted-foreground mt-1">
            {allEventsWithAmount.length} événement(s)
          </p>
        </div>
      </div>

      {/* Section Téléchargement Factures ZIP - VISIBLE */}
      <div className="mb-6 p-4 bg-gradient-to-r from-purple-500/10 to-pink-500/10 border border-purple-500/30 rounded-xl">
        <h3 className="font-semibold text-base mb-4 flex items-center gap-2">
          <Download className="w-5 h-5 text-purple-400" />
          📦 Télécharger les factures (ZIP) - VERSION 2.0
        </h3>
        
        <div className="flex flex-col gap-3">
          <div className="flex items-center gap-2">
            <input
              type="checkbox"
              id="use-period-venue"
              checked={usePeriod}
              onChange={(e) => setUsePeriod(e.target.checked)}
              className="w-4 h-4"
            />
            <label htmlFor="use-period-venue" className="text-sm cursor-pointer">
              Filtrer par période personnalisée
            </label>
          </div>
          
          {usePeriod && (
            <div className="flex gap-2">
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="rounded-lg px-3 py-2 bg-black/20 border border-white/10 text-sm"
                placeholder="Date début"
              />
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="rounded-lg px-3 py-2 bg-black/20 border border-white/10 text-sm"
                placeholder="Date fin"
              />
            </div>
          )}
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
            {/* MÉTHODE DE PAIEMENT - EN PREMIER (À GAUCHE) */}
            <Select value={zipPaymentMethod} onValueChange={setZipPaymentMethod}>
              <SelectTrigger className="rounded-full">
                <SelectValue placeholder="Méthode paiement" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">💳 Toutes méthodes</SelectItem>
                <SelectItem value="guso">GUSO</SelectItem>
                <SelectItem value="facture">Facture</SelectItem>
                <SelectItem value="especes">Espèces</SelectItem>
                <SelectItem value="virement">Virement</SelectItem>
                <SelectItem value="cheque">Chèque</SelectItem>
                <SelectItem value="promotion">Promotion</SelectItem>
              </SelectContent>
            </Select>
            
            {/* TYPE ÉVÉNEMENT - AU MILIEU */}
            <Select value={zipEventType} onValueChange={setZipEventType}>
              <SelectTrigger className="rounded-full">
                <SelectValue placeholder="Type événement" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">📅 Tous les types</SelectItem>
                <SelectItem value="jam">🎵 Jams</SelectItem>
                <SelectItem value="concert">🎸 Concerts</SelectItem>
                <SelectItem value="karaoke">🎤 Karaoké</SelectItem>
                <SelectItem value="spectacle">🎭 Spectacles</SelectItem>
              </SelectContent>
            </Select>
            
            {/* STATUT PAIEMENT - À DROITE */}
            <Select value={zipPaymentStatus} onValueChange={setZipPaymentStatus}>
              <SelectTrigger className="rounded-full">
                <SelectValue placeholder="Statut paiement" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">💰 Tous statuts</SelectItem>
                <SelectItem value="paid">✅ Payées</SelectItem>
                <SelectItem value="pending">⏳ En attente</SelectItem>
                <SelectItem value="cancelled">❌ Annulées</SelectItem>
              </SelectContent>
            </Select>
          </div>
          
          <div className="flex flex-wrap gap-2">
            <Button 
              onClick={downloadInvoicesZip} 
              variant="default" 
              className="rounded-full gap-2 bg-gradient-to-r from-purple-500 to-pink-500 hover:from-purple-600 hover:to-pink-600"
              disabled={downloadingZip || (usePeriod && (!startDate || !endDate))}
            >
              {downloadingZip ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Téléchargement...
                </>
              ) : (
                <>
                  <Download className="w-4 h-4" />
                  Télécharger ZIP
                </>
              )}
            </Button>

            <Button onClick={exportToCSV} variant="outline" className="rounded-full gap-2">
              <Download className="w-4 h-4" />
              Exporter CSV
            </Button>
          </div>
        </div>
      </div>

      {/* Filtres */}
      <div className="space-y-4 mb-6 p-4 bg-muted/30 rounded-xl">
        <h3 className="font-semibold text-base mb-3">🔍 Filtres</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <Label className="text-sm mb-2 block">Méthode de paiement</Label>
            <select
              value={accountingFilters.payment_method}
              onChange={(e) => setAccountingFilters({...accountingFilters, payment_method: e.target.value})}
              className="w-full h-10 px-3 bg-black/20 border border-white/10 rounded-md text-white"
            >
              <option value="all">Toutes les méthodes</option>
              <option value="guso">GUSO</option>
              <option value="facture">Facture</option>
              <option value="especes">Espèces</option>
              <option value="virement">Virement</option>
              <option value="cheque">Chèque</option>
              <option value="promotion">Promotion</option>
            </select>
          </div>

          <div>
            <Label className="text-sm mb-2 block">Statut</Label>
            <select
              value={accountingFilters.payment_status}
              onChange={(e) => setAccountingFilters({...accountingFilters, payment_status: e.target.value})}
              className="w-full h-10 px-3 bg-black/20 border border-white/10 rounded-md text-white"
            >
              <option value="all">Tous les statuts</option>
              <option value="paid">Payé</option>
              <option value="pending">En attente</option>
              <option value="cancelled">Annulé</option>
            </select>
          </div>

          <div>
            <Label className="text-sm mb-2 block">Type d'événement</Label>
            <select
              value={accountingFilters.event_type}
              onChange={(e) => setAccountingFilters({...accountingFilters, event_type: e.target.value})}
              className="w-full h-10 px-3 bg-black/20 border border-white/10 rounded-md text-white"
            >
              <option value="all">Tous les types</option>
              <option value="concert">Concerts</option>
              <option value="jam">Bœufs</option>
              <option value="karaoke">Karaoké</option>
              <option value="spectacle">Spectacles</option>
            </select>
          </div>
        </div>
      </div>

      {/* Liste des événements */}
      <div className="space-y-3">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold text-base">
            📋 Événements ({filteredEvents.length})
          </h3>
          {filteredEvents.length > 0 && (
            <Button 
              variant="outline" 
              size="sm" 
              className="rounded-full"
              onClick={exportToCSV}
            >
              <Download className="w-4 h-4 mr-2" />
              Exporter CSV
            </Button>
          )}
        </div>

        {filteredEvents.length === 0 ? (
          <div className="text-center py-12 text-muted-foreground glassmorphism rounded-xl">
            <FileText className="w-12 h-12 mx-auto mb-4 opacity-50" />
            <p>Aucun événement trouvé</p>
            <p className="text-sm mt-2">Ajustez les filtres ou créez de nouveaux événements</p>
          </div>
        ) : (
          <div className="space-y-3">
            {filteredEvents.map((event, idx) => (
              <div key={`${getEventType(event)}-${event.id || idx}`} role="button" tabIndex={0}
                onClick={() => onViewEventDetails(event, getEventType(event))}
                onKeyDown={(e) => e.key === "Enter" && onViewEventDetails(event, getEventType(event))}
                title="Cliquez pour modifier l'événement" data-testid={`accounting-event-${event.id}`}
                className="p-4 bg-black/20 rounded-xl border border-white/10 hover:border-primary/30 transition-colors cursor-pointer">
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <span className="px-2 py-1 bg-primary/20 text-primary text-xs rounded-full font-medium">
                        {getEventTypeLabel(event)}
                      </span>
                      <h4 className="font-semibold">{event.title || event.name || 'Sans titre'}</h4>
                    </div>
                    
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                      <div>
                        <span className="text-muted-foreground">Date:</span>{' '}
                        <span className="font-medium">{event.date}</span>
                      </div>
                      <div>
                        <span className="text-muted-foreground">Méthode:</span>{' '}
                        <span className="font-medium">{getPaymentMethodLabel(event.payment_method)}</span>
                      </div>
                      <div>
                        <span className="text-muted-foreground">Montant:</span>{' '}
                        <span className="font-bold text-primary">{event.amount ? `${parseFloat(event.amount).toFixed(2)} €` : 'À saisir'}</span>
                      </div>
                      <div>
                        <span className="text-muted-foreground">Statut:</span>{' '}
                        <span className={`font-medium ${getPaymentStatusColor(event.payment_status)}`}>
                          {getPaymentStatusLabel(event.payment_status)}
                        </span>
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex flex-wrap items-center gap-2 justify-end" onClick={(e) => e.stopPropagation()}>
                    <label className="cursor-pointer" data-testid={`accounting-upload-invoice-${event.id}`}>
                      <input type="file" accept="application/pdf,image/jpeg,image/png,image/webp" className="hidden"
                        onChange={(e) => { uploadInvoice(event, e.target.files?.[0]); e.target.value = ""; }} />
                      <span className="inline-flex items-center gap-1 px-3 h-8 rounded-full border border-white/15 text-xs hover:border-primary/50">
                        {uploadingId === event.id ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Upload className="w-3.5 h-3.5" />}
                        {event.invoice_file ? "Remplacer la facture" : "Ajouter la facture"}
                      </span>
                    </label>
                    {event.invoice_file && (
                      <Button variant="outline" size="sm" className="rounded-full h-8 text-xs"
                        onClick={() => downloadSingleInvoice(event)} data-testid={`accounting-download-invoice-${event.id}`}>
                        <Download className="w-3.5 h-3.5 mr-1" /> Télécharger
                      </Button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Décharge légale — Jam Connexion n'est pas un logiciel de compta/facturation */}
      <p
        data-testid="accounting-disclaimer-venue"
        className="text-[11px] leading-relaxed text-muted-foreground/70 italic text-center pt-4 pb-2 px-4"
      >
        ℹ️ Jam Connexion est un outil d&apos;aide au suivi de votre activité. Ce n&apos;est ni un logiciel de comptabilité, ni un logiciel de facturation officiel. Les données affichées sont indicatives : vérifiez et conservez vos propres justificatifs. Jam Connexion ne peut être tenu responsable d&apos;une éventuelle perte de données ou d&apos;une erreur de saisie.
      </p>
    </div>
  );
}
