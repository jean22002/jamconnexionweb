import { useCallback, useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Plus, Search } from "lucide-react";
import { Button } from "../../../components/ui/button";
import { Label } from "../../../components/ui/label";
import { Textarea } from "../../../components/ui/textarea";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "../../../components/ui/dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../../components/ui/select";
import { REGIONS_FRANCE, DEPARTEMENTS_FRANCE } from "../../../data/france-locations";
import { GEAR_TYPES, GEAR_CATEGORIES, GEAR_SUBCATEGORIES } from "../../../data/gear-ads";
import GearAdForm from "./GearAdForm";
import GearAdCard from "./GearAdCard";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const auth = () => ({ headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } });
const ALL = "__all__";
const EMPTY = { type: ALL, category: ALL, subcategory: ALL, region: ALL, department: ALL };
const errMsg = (e) => { const d = e.response?.data?.detail; return typeof d === "string" ? d : d?.message || "Erreur"; };

function F({ label, value, onChange, options, testId }) {
  return (
    <div className="space-y-1">
      <Label className="text-xs">{label}</Label>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger className="bg-black/20 border-white/10" data-testid={testId}><SelectValue /></SelectTrigger>
        <SelectContent className="bg-background border-white/10 max-h-[300px]">
          <SelectItem value={ALL}>Tous</SelectItem>
          {Object.entries(options).map(([v, l]) => <SelectItem key={v} value={v}>{l}</SelectItem>)}
        </SelectContent>
      </Select>
    </div>
  );
}

function ContactDialog({ ad, onClose }) {
  const [text, setText] = useState("");
  const send = async () => {
    try {
      await axios.post(`${API}/messages`, { recipient_id: ad.author.user_id, subject: `Annonce : ${ad.title}`, content: text }, auth());
      toast.success("Message envoyé");
      onClose();
    } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <Dialog open={!!ad} onOpenChange={onClose}>
      <DialogContent className="glassmorphism border-white/10 max-w-md" data-testid="gear-contact-dialog">
        <DialogHeader><DialogTitle>Contacter {ad?.author?.name}</DialogTitle></DialogHeader>
        <p className="text-sm text-muted-foreground">À propos de : {ad?.title}</p>
        <Textarea rows={4} value={text} onChange={(e) => setText(e.target.value)} placeholder="Bonjour, ton annonce m'intéresse…" data-testid="gear-contact-text" />
        <Button className="rounded-full" disabled={!text.trim()} onClick={send} data-testid="gear-contact-send">Envoyer</Button>
      </DialogContent>
    </Dialog>
  );
}

export default function GearAdsTab() {
  const [view, setView] = useState("all");
  const [filters, setFilters] = useState(EMPTY);
  const [ads, setAds] = useState([]);
  const [form, setForm] = useState(null);
  const [contact, setContact] = useState(null);
  const myId = JSON.parse(localStorage.getItem("user") || "{}").id;

  const [applied, setApplied] = useState(null);
  const load = useCallback(() => {
    if (view === "all" && !applied) { setAds([]); return; }
    const params = view === "my" ? {} : Object.fromEntries(Object.entries(applied).filter(([, v]) => v !== ALL));
    axios.get(`${API}/gear-ads${view === "my" ? "/my" : ""}`, { ...auth(), params })
      .then((r) => setAds(r.data || [])).catch((e) => toast.error(errMsg(e)));
  }, [applied, view]);
  useEffect(load, [load]);

  const act = (fn, ok) => async (ad) => { try { await fn(ad); toast.success(ok); load(); } catch (e) { toast.error(errMsg(e)); } };
  const save = async (data) => {
    try {
      if (form.id) await axios.put(`${API}/gear-ads/${form.id}`, data, auth());
      else await axios.post(`${API}/gear-ads`, data, auth());
      toast.success(form.id ? "Annonce modifiée" : "Annonce publiée pour 6 mois");
      setForm(null); load();
    } catch (e) { toast.error(errMsg(e)); }
  };
  const set = (k) => (v) => setFilters((f) => ({ ...f, [k]: v, ...(k === "category" ? { subcategory: ALL } : {}), ...(k === "region" ? { department: ALL } : {}) }));
  const subs = filters.category === ALL ? {} : Object.fromEntries(GEAR_SUBCATEGORIES[filters.category].map((s) => [s, s]));
  const depts = Object.fromEntries(DEPARTEMENTS_FRANCE.filter((d) => filters.region === ALL || d.region === filters.region).map((d) => [d.code, `${d.code} - ${d.nom}`]));

  return (
    <div className="space-y-6" data-testid="gear-ads-tab">
      <div className="glassmorphism rounded-2xl p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-heading font-semibold text-xl">🎛️ Annonces matos</h2>
            <p className="text-sm text-muted-foreground">Achète, vends ou cherche du matériel entre musiciens. Annonces en ligne 6 mois.</p>
          </div>
          <Button className="rounded-full gap-2" onClick={() => setForm({})} data-testid="gear-new-ad"><Plus className="w-4 h-4" /> Déposer une annonce</Button>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant={view === "all" ? "default" : "outline"} className="rounded-full" onClick={() => setView("all")} data-testid="gear-view-all">Toutes les annonces</Button>
          <Button size="sm" variant={view === "my" ? "default" : "outline"} className="rounded-full" onClick={() => setView("my")} data-testid="gear-view-my">Mes annonces</Button>
        </div>
        {view === "all" && (
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <F label="Type" value={filters.type} onChange={set("type")} options={GEAR_TYPES} testId="gear-filter-type" />
            <F label="Catégorie" value={filters.category} onChange={set("category")} options={GEAR_CATEGORIES} testId="gear-filter-category" />
            <F label="Sous-catégorie" value={filters.subcategory} onChange={set("subcategory")} options={subs} testId="gear-filter-subcategory" />
            <F label="Région" value={filters.region} onChange={set("region")} options={Object.fromEntries(REGIONS_FRANCE.map((r) => [r, r]))} testId="gear-filter-region" />
            <F label="Département" value={filters.department} onChange={set("department")} options={depts} testId="gear-filter-department" />
            <div className="col-span-2 md:col-span-5 flex gap-2">
              <Button className="rounded-full gap-2" onClick={() => setApplied({ ...filters })} data-testid="gear-search"><Search className="w-4 h-4" /> Rechercher</Button>
              <Button variant="outline" className="rounded-full" onClick={() => setFilters(EMPTY)} data-testid="gear-reset">Réinitialiser</Button>
            </div>
          </div>
        )}
      </div>
      {view === "all" && !applied ? (
        <p className="text-center text-muted-foreground py-12" data-testid="gear-idle">Choisis tes filtres puis appuie sur « Rechercher »</p>
      ) : ads.length === 0 ? (
        <p className="text-center text-muted-foreground py-12" data-testid="gear-empty">Aucune annonce pour le moment</p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {ads.map((ad) => (
            <GearAdCard key={ad.id} ad={ad} mine={ad.author?.user_id === myId}
              onContact={setContact} onEdit={setForm}
              onSold={act((a) => axios.post(`${API}/gear-ads/${a.id}/sold`, {}, auth()), "Annonce marquée vendue")}
              onRenew={act((a) => axios.post(`${API}/gear-ads/${a.id}/renew`, {}, auth()), "Annonce remise en ligne pour 6 mois")}
              onDelete={(a) => window.confirm("Supprimer cette annonce ?") && act((x) => axios.delete(`${API}/gear-ads/${x.id}`, auth()), "Annonce supprimée")(a)} />
          ))}
        </div>
      )}
      {form && <GearAdForm open initial={form} onClose={() => setForm(null)} onSubmit={save} />}
      {contact && <ContactDialog ad={contact} onClose={() => setContact(null)} />}
    </div>
  );
}
