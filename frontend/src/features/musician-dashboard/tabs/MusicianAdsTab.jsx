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
import { MUSIC_STYLES_LIST } from "../../../data/music-styles";
import { AD_JOIN_TYPES } from "../../../data/musician-ads";
import MusicianAdForm, { ProfileSelect } from "./MusicianAdForm";
import MusicianAdCard from "./MusicianAdCard";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const auth = () => ({ headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } });
const ALL = "__all__";
const EMPTY = { profile: ALL, join_type: ALL, style: ALL, region: ALL, department: ALL };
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
      await axios.post(`${API}/messages`, { recipient_id: ad.author.user_id, subject: `Annonce musicien dispo : ${ad.title}`, content: text }, auth());
      toast.success("Message envoyé");
      onClose();
    } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <Dialog open={!!ad} onOpenChange={onClose}>
      <DialogContent className="glassmorphism border-white/10 max-w-md" data-testid="musician-ad-contact-dialog">
        <DialogHeader><DialogTitle>Contacter {ad?.author?.name}</DialogTitle></DialogHeader>
        <p className="text-sm text-muted-foreground">À propos de : {ad?.title}</p>
        <Textarea rows={4} value={text} onChange={(e) => setText(e.target.value)} placeholder="Salut, notre groupe cherche justement…" data-testid="musician-ad-contact-text" />
        <Button className="rounded-full" disabled={!text.trim()} onClick={send} data-testid="musician-ad-contact-send">Envoyer</Button>
      </DialogContent>
    </Dialog>
  );
}

export default function MusicianAdsTab() {
  const [view, setView] = useState("all");
  const [filters, setFilters] = useState(EMPTY);
  const [applied, setApplied] = useState(null);
  const [ads, setAds] = useState([]);
  const [form, setForm] = useState(null);
  const [contact, setContact] = useState(null);
  const myId = JSON.parse(localStorage.getItem("user") || "{}").id;

  const load = useCallback(() => {
    if (view === "all" && !applied) { setAds([]); return; }
    const params = view === "my" ? {} : Object.fromEntries(Object.entries(applied).filter(([, v]) => v !== ALL));
    axios.get(`${API}/musician-ads${view === "my" ? "/my" : ""}`, { ...auth(), params })
      .then((r) => setAds(r.data || [])).catch((e) => toast.error(errMsg(e)));
  }, [applied, view]);
  useEffect(load, [load]);

  const act = (fn, ok) => async (ad) => { try { await fn(ad); toast.success(ok); load(); } catch (e) { toast.error(errMsg(e)); } };
  const save = async (data) => {
    try {
      if (form.id) await axios.put(`${API}/musician-ads/${form.id}`, data, auth());
      else await axios.post(`${API}/musician-ads`, data, auth());
      toast.success(form.id ? "Annonce modifiée" : "Annonce publiée pour 6 mois");
      setForm(null); load();
    } catch (e) { toast.error(errMsg(e)); }
  };
  const set = (k) => (v) => setFilters((f) => ({ ...f, [k]: v, ...(k === "region" ? { department: ALL } : {}) }));
  const depts = Object.fromEntries(DEPARTEMENTS_FRANCE.filter((d) => filters.region === ALL || d.region === filters.region).map((d) => [d.code, `${d.code} - ${d.nom}`]));

  return (
    <div className="space-y-6" data-testid="musician-ads-tab">
      <div className="glassmorphism rounded-2xl p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-heading font-semibold text-xl">🎤 Musiciens dispo</h2>
            <p className="text-sm text-muted-foreground">Trouve le musicien qui manque à ta formation, ou fais savoir que tu cherches un groupe. Annonces en ligne 6 mois.</p>
          </div>
          <Button className="rounded-full gap-2" onClick={() => setForm({})} data-testid="musician-ad-new"><Plus className="w-4 h-4" /> Poster une annonce</Button>
        </div>
        <div className="flex gap-2">
          <Button size="sm" variant={view === "all" ? "default" : "outline"} className="rounded-full" onClick={() => setView("all")} data-testid="musician-ads-view-all">Toutes les annonces</Button>
          <Button size="sm" variant={view === "my" ? "default" : "outline"} className="rounded-full" onClick={() => setView("my")} data-testid="musician-ads-view-my">Mes annonces</Button>
        </div>
        {view === "all" && (
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            <div className="space-y-1"><Label className="text-xs">Profil</Label><ProfileSelect value={filters.profile} onChange={set("profile")} testId="musician-ads-filter-profile" allLabel="Tous" /></div>
            <F label="Cherche à intégrer" value={filters.join_type} onChange={set("join_type")} options={AD_JOIN_TYPES} testId="musician-ads-filter-join" />
            <F label="Style" value={filters.style} onChange={set("style")} options={Object.fromEntries(MUSIC_STYLES_LIST.map((s) => [s, s]))} testId="musician-ads-filter-style" />
            <F label="Région" value={filters.region} onChange={set("region")} options={Object.fromEntries(REGIONS_FRANCE.map((r) => [r, r]))} testId="musician-ads-filter-region" />
            <F label="Département" value={filters.department} onChange={set("department")} options={depts} testId="musician-ads-filter-department" />
            <div className="col-span-2 md:col-span-5 flex gap-2">
              <Button className="rounded-full gap-2" onClick={() => setApplied({ ...filters })} data-testid="musician-ads-search"><Search className="w-4 h-4" /> Rechercher</Button>
              <Button variant="outline" className="rounded-full" onClick={() => setFilters(EMPTY)} data-testid="musician-ads-reset">Réinitialiser</Button>
            </div>
          </div>
        )}
      </div>
      {view === "all" && !applied ? (
        <p className="text-center text-muted-foreground py-12" data-testid="musician-ads-idle">Choisis tes filtres puis appuie sur « Rechercher »</p>
      ) : ads.length === 0 ? (
        <p className="text-center text-muted-foreground py-12" data-testid="musician-ads-empty">Aucune annonce pour le moment</p>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {ads.map((ad) => (
            <MusicianAdCard key={ad.id} ad={ad} mine={ad.author?.user_id === myId}
              onContact={setContact} onEdit={setForm}
              onFound={act((a) => axios.post(`${API}/musician-ads/${a.id}/found`, {}, auth()), "Bravo ! Annonce retirée")}
              onRenew={act((a) => axios.post(`${API}/musician-ads/${a.id}/renew`, {}, auth()), "Annonce remise en ligne pour 6 mois")}
              onDelete={(a) => window.confirm("Supprimer cette annonce ?") && act((x) => axios.delete(`${API}/musician-ads/${x.id}`, auth()), "Annonce supprimée")(a)} />
          ))}
        </div>
      )}
      {form && <MusicianAdForm open initial={form} onClose={() => setForm(null)} onSubmit={save} />}
      {contact && <ContactDialog ad={contact} onClose={() => setContact(null)} />}
    </div>
  );
}
