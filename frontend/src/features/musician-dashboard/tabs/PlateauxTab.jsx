// Build 217 — Onglet "Plateaux" du dashboard musicien.
// Deux modes via un select :
//   - "Créer un plateau"  : form avec sélection de projets (groupes/solo/duo) et admin auto-ajouté
//   - "Intégrer un plateau": liste des plateaux avec places vacantes + filtres + CTA proposer son projet
//
// Les notifications d'invitation ouvrent une modale accepter/refuser via NotificationCenter (non modifié ici).

import React, { useState, useEffect, useMemo } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Button } from "../../../components/ui/button";
import { Input } from "../../../components/ui/input";
import { Label } from "../../../components/ui/label";
import { Textarea } from "../../../components/ui/textarea";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from "../../../components/ui/dialog";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../../../components/ui/select";
import { Badge } from "../../../components/ui/badge";
import { Card } from "../../../components/ui/card";
import { Users, Plus, Trash2, UserPlus, Eye, Loader2, Pencil, Search, UserMinus } from "lucide-react";
import { useNavigate } from "react-router-dom";
import PlateauCandidatureBrowser from "./PlateauCandidatureBrowser";
import { MUSIC_STYLES_LIST } from "../../../data/music-styles";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

function authHeader() {
  const t = localStorage.getItem("token");
  return t ? { Authorization: `Bearer ${t}` } : {};
}

function PlateauCard({ plateau, onOpenDetail, onOpenJoin, canJoin = false, isAdmin = false }) {
  const vacant = plateau.vacant_slots ?? 0;
  const shown = (plateau.members || []).filter((m) => m.status !== "rejected");
  return (
    <Card
      data-testid={`plateau-card-${plateau.id}`}
      className="p-5 cursor-pointer hover:border-primary/50 transition-all"
      onClick={() => onOpenDetail && onOpenDetail(plateau)}
    >
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex-1 min-w-0">
          <h3 className="font-heading font-bold text-lg truncate">{plateau.title}</h3>
          <p className="text-xs text-muted-foreground">Admin : {plateau.members?.[0]?.project_name || plateau.admin_name}</p>
          {isAdmin && (
            <p className="text-xs text-primary flex items-center gap-1 mt-1" data-testid={`plateau-card-edit-hint-${plateau.id}`}>
              <Pencil className="w-3 h-3" /> Cliquez pour modifier
            </p>
          )}
        </div>
        {vacant > 0 && (
          <Badge className="bg-amber-500/20 text-amber-400 border-amber-500/30 shrink-0">
            {vacant} place{vacant > 1 ? "s" : ""} libre{vacant > 1 ? "s" : ""}
          </Badge>
        )}
        {plateau.status === "active" && (
          <Badge className="bg-emerald-500/20 text-emerald-400 border-emerald-500/30 shrink-0">
            ✓ Complet
          </Badge>
        )}
      </div>

      {plateau.description && (
        <p className="text-sm text-muted-foreground mb-3 line-clamp-2">{plateau.description}</p>
      )}

      <div className="space-y-1.5 mb-3">
        {shown.map((m, idx) => (
          <div key={`${m.musician_id}-${m.band_id || "solo"}`} className="flex items-center gap-2 text-sm" data-testid={`plateau-card-member-${plateau.id}-${idx}`}>
            <div className="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center text-xs">
              🎸
            </div>
            <span className="font-medium truncate">{m.project_name}</span>
            {m.music_styles?.length > 0 && (
              <span className="text-xs text-muted-foreground truncate">
                · {m.music_styles.slice(0, 2).join(", ")}
              </span>
            )}
            {idx === 0 && plateau.members?.[0] === m
              ? <span className="ml-auto text-[11px] text-primary flex-shrink-0">👑 Admin</span>
              : m.status === "pending" && <span className="ml-auto text-[11px] text-amber-400 flex-shrink-0">⏳ En attente</span>}
          </div>
        ))}
      </div>

      {canJoin && vacant > 0 && (
        <Button
          size="sm"
          className="w-full"
          data-testid={`plateau-join-btn-${plateau.id}`}
          onClick={(e) => {
            e.stopPropagation();
            onOpenJoin(plateau);
          }}
        >
          <UserPlus className="w-4 h-4 mr-2" /> Proposer mon projet
        </Button>
      )}
    </Card>
  );
}

// Build 227 — Admin : demandes d'intégration en attente (aligné mobile §2.10/2.11)
function JoinRequestsSection({ plateauId, onChanged }) {
  const [requests, setRequests] = useState([]);
  const [busyId, setBusyId] = useState(null);

  const load = async () => {
    try {
      const r = await axios.get(`${API}/plateaus/${plateauId}/join-requests`, { headers: authHeader() });
      setRequests(Array.isArray(r.data) ? r.data : []);
    } catch {
      setRequests([]);
    }
  };

  useEffect(() => { load(); }, [plateauId]); // eslint-disable-line react-hooks/exhaustive-deps

  const respond = async (req, accept) => {
    setBusyId(req.id);
    try {
      await axios.post(
        `${API}/plateaus/${plateauId}/respond-join-request`,
        { accept },
        { headers: authHeader(), params: { join_request_id: req.id } }
      );
      toast.success(accept ? `${req.project_name} a rejoint le plateau 🎸` : "Demande refusée");
      await load();
      onChanged && onChanged();
    } catch (e) {
      const d = e.response?.data?.detail;
      toast.error(typeof d === "string" ? d : d?.message || "Erreur");
    }
    setBusyId(null);
  };

  return (
    <div className="space-y-2 mt-4" data-testid="plateau-join-requests-section">
      <h4 className="font-semibold text-sm">Demandes d'intégration ({requests.length})</h4>
      {requests.length === 0 ? (
        <p className="text-xs text-muted-foreground" data-testid="plateau-join-requests-empty">Aucune demande en attente</p>
      ) : (
        requests.map((req) => (
          <div key={req.id} className="flex items-center justify-between gap-3 p-3 border border-amber-500/30 rounded-lg" data-testid={`plateau-join-request-${req.id}`}>
            <div className="min-w-0">
              <p className="font-medium truncate">{req.project_name}</p>
              <p className="text-xs text-muted-foreground truncate">
                {req.project_kind === "band" ? "Groupe" : "Solo"}
                {req.music_styles?.length > 0 ? ` · ${req.music_styles.slice(0, 2).join(", ")}` : ""}
              </p>
            </div>
            <div className="flex gap-2 shrink-0">
              <Button size="sm" disabled={busyId === req.id} onClick={() => respond(req, true)} data-testid={`plateau-join-accept-${req.id}`}>
                Accepter
              </Button>
              <Button size="sm" variant="outline" disabled={busyId === req.id} onClick={() => respond(req, false)} data-testid={`plateau-join-reject-${req.id}`}>
                Refuser
              </Button>
            </div>
          </div>
        ))
      )}
    </div>
  );
}

const APP_STATUS = {
  pending: { label: "⏳ En attente", cls: "border-amber-500/50 text-amber-400" },
  accepted: { label: "✓ Acceptée", cls: "border-emerald-500/50 text-emerald-400" },
  rejected: { label: "✗ Refusée", cls: "border-red-500/50 text-red-400" },
};

function usePlateauResource(plateauId, path, enabled) {
  const [items, setItems] = useState([]);
  useEffect(() => {
    if (!enabled) return;
    axios.get(`${API}/plateaus/${plateauId}/${path}`, { headers: authHeader() })
      .then((r) => setItems(Array.isArray(r.data) ? r.data : []))
      .catch(() => setItems([]));
  }, [plateauId, path, enabled]);
  return items;
}

// Build 237 — Candidatures envoyées par le plateau + concerts à venir
function PlateauActivitySection({ plateauId, enabled }) {
  const apps = usePlateauResource(plateauId, "applications", enabled);
  const concerts = usePlateauResource(plateauId, "concerts?upcoming=true", enabled);
  if (!enabled) return null;
  return (
    <div className="grid gap-4 mt-4">
      <div className="space-y-2" data-testid="plateau-applications-section">
        <h4 className="font-semibold text-sm">📨 Candidatures ({apps.length})</h4>
        {apps.length === 0 ? (
          <p className="text-xs text-muted-foreground">Aucune candidature envoyée</p>
        ) : apps.map((a) => {
          const st = APP_STATUS[a.status] || APP_STATUS.pending;
          return (
            <div key={a.id} className="flex items-center justify-between gap-3 p-3 border rounded-lg" data-testid={`plateau-application-${a.id}`}>
              <div className="min-w-0">
                <p className="font-medium truncate">{a.slot?.venue_name || "Créneau supprimé"}</p>
                {a.slot && (
                  <p className="text-xs text-muted-foreground truncate">
                    {a.slot.venue_city ? `${a.slot.venue_city} · ` : ""}{a.slot.date}{(a.slot.time || a.slot.start_time) ? ` · ${a.slot.time || a.slot.start_time}` : ""}
                  </p>
                )}
              </div>
              <Badge variant="outline" className={st.cls}>{st.label}</Badge>
            </div>
          );
        })}
      </div>
      <div className="space-y-2" data-testid="plateau-concerts-section">
        <h4 className="font-semibold text-sm">📅 Concerts à venir ({concerts.length})</h4>
        {concerts.length === 0 ? (
          <p className="text-xs text-muted-foreground">Aucun concert programmé</p>
        ) : concerts.map((c) => (
          <div key={c.id} className="p-3 border border-emerald-500/30 rounded-lg" data-testid={`plateau-concert-${c.id}`}>
            <p className="font-medium truncate">{c.venue_name}{c.venue_city ? ` (${c.venue_city})` : ""}</p>
            <p className="text-xs text-muted-foreground">
              {c.date}{c.start_time ? ` · ${c.start_time}` : ""}{c.end_time ? ` – ${c.end_time}` : ""}{c.title ? ` · ${c.title}` : ""}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}

// Build 295 — annuaire des projets (solo + groupes) partagé création / invitation
function useProjectDirectory(currentUserId, search, enabled = true) {
  const [musicians, setMusicians] = useState([]);
  const [loading, setLoading] = useState(false);
  useEffect(() => {
    if (!enabled) return;
    (async () => {
      setLoading(true);
      try {
        // Backend plafonne limit à 100 → pagination (max 5 pages)
        const list = [];
        for (let page = 1; page <= 5; page++) {
          const r = await axios.get(`${API}/musicians`, { headers: authHeader(), params: { limit: 100, page } });
          const chunk = Array.isArray(r.data) ? r.data : [];
          list.push(...chunk);
          if (chunk.length < 100) break;
        }
        // Exclut l'utilisateur courant (il est déjà admin)
        setMusicians(list.filter((m) => m.user_id !== currentUserId));
      } catch {
        setMusicians([]);
      }
      setLoading(false);
    })();
  }, [currentUserId, enabled]);

  const availableProjects = useMemo(() => {
    const q = search.trim().toLowerCase();
    const projects = [];
    musicians.forEach((m) => {
      const pseudo = m.pseudo || m.stage_name || "Musicien";
      // Projet solo
      projects.push({
        musician_id: m.id,
        project_kind: "solo",
        band_id: null,
        label: pseudo,
        sub: `${(m.music_styles || []).slice(0, 2).join(", ") || "Solo"} · ${m.city || ""}`,
      });
      // Groupes/projets inline
      (m.bands || []).forEach((b) => {
        const bid = b.id || b.band_id;
        if (!bid) return;
        projects.push({
          musician_id: m.id,
          project_kind: "band",
          band_id: bid,
          label: b.name || "Groupe",
          sub: `${(b.music_styles || []).slice(0, 2).join(", ") || "Groupe"} · ${m.city || ""}`,
        });
      });
    });
    if (!q) return projects.slice(0, 50);
    return projects
      .filter((p) => p.label.toLowerCase().includes(q) || (p.sub || "").toLowerCase().includes(q))
      .slice(0, 50);
  }, [musicians, search]);

  return { loading, availableProjects };
}

function InviteMembersSection({ plateau, onChanged }) {
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(null);
  const { loading, availableProjects } = useProjectDirectory(plateau.admin_user_id, search);
  const taken = new Set((plateau.members || []).map((m) => `${m.musician_id}-${m.band_id || "solo"}`));
  const used = (plateau.members || []).filter((m) => m.status !== "rejected").length;
  const free = (plateau.max_members || 4) - used;
  const candidates = availableProjects.filter((p) => !taken.has(`${p.musician_id}-${p.band_id || "solo"}`)).slice(0, 30);
  const invite = async (p) => {
    const key = `${p.musician_id}-${p.band_id || "solo"}`;
    setBusy(key);
    try {
      const r = await axios.post(`${API}/plateaus/${plateau.id}/invite`, { members: [{ musician_id: p.musician_id, project_kind: p.project_kind, band_id: p.band_id }] }, { headers: authHeader() });
      toast.success(`Invitation envoyée à ${p.label} 📨`);
      onChanged(r.data);
    } catch (e) {
      const d = e.response?.data?.detail;
      toast.error(typeof d === "string" ? d : d?.message || "Erreur");
    }
    setBusy(null);
  };
  if (free <= 0) {
    return <p className="text-xs text-muted-foreground mt-3" data-testid="plateau-invite-full">Plateau complet : augmentez le nombre max de projets (Modifier) ou retirez un membre pour inviter.</p>;
  }
  return (
    <div className="space-y-2 mt-4" data-testid="plateau-invite-section">
      <h4 className="font-semibold text-sm">Inviter un projet ({free} place{free > 1 ? "s" : ""} libre{free > 1 ? "s" : ""})</h4>
      <Input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Rechercher un musicien, groupe, ville, style…" data-testid="plateau-invite-search" />
      <div className="max-h-56 overflow-y-auto border rounded-lg">
        {loading ? (
          <div className="p-4 text-center text-sm text-muted-foreground"><Loader2 className="w-4 h-4 animate-spin inline mr-2" />Chargement…</div>
        ) : candidates.length === 0 ? (
          <div className="p-4 text-center text-sm text-muted-foreground" data-testid="plateau-invite-empty">Aucun projet trouvé</div>
        ) : candidates.map((p) => {
          const key = `${p.musician_id}-${p.band_id || "solo"}`;
          return (
            <div key={key} className="flex items-center justify-between gap-2 p-2.5 border-b last:border-b-0">
              <div className="min-w-0">
                <p className="text-sm font-medium truncate">{p.label} <span className="text-xs text-muted-foreground">· {p.project_kind === "solo" ? "Solo" : "Groupe"}</span></p>
                <p className="text-xs text-muted-foreground truncate">{p.sub}</p>
              </div>
              <Button size="sm" variant="outline" disabled={busy === key} onClick={() => invite(p)} data-testid={`plateau-invite-${key}`}>
                <UserPlus className="w-3.5 h-3.5 mr-1" /> Inviter
              </Button>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// Build 294 — l'admin modifie son plateau depuis la carte
function PlateauEditForm({ plateau, onSaved, onCancel }) {
  const accepted = (plateau.members || []).filter((m) => m.status === "accepted").length;
  const [form, setForm] = useState({ title: plateau.title || "", description: plateau.description || "", max_members: plateau.max_members || 4 });
  const [saving, setSaving] = useState(false);
  const save = async () => {
    if (!form.title.trim()) return toast.error("Le titre est requis");
    setSaving(true);
    try {
      const r = await axios.patch(`${API}/plateaus/${plateau.id}`, { ...form, title: form.title.trim(), description: form.description.trim() }, { headers: authHeader() });
      toast.success("Plateau modifié");
      onSaved(r.data);
    } catch (e) {
      const d = e.response?.data?.detail;
      toast.error(typeof d === "string" ? d : d?.message || "Erreur lors de la modification");
    }
    setSaving(false);
  };
  return (
    <div className="space-y-3 p-4 border border-primary/30 rounded-lg bg-primary/5" data-testid="plateau-edit-form">
      <div>
        <Label>Titre du plateau *</Label>
        <Input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} data-testid="plateau-edit-title" />
      </div>
      <div>
        <Label>Description</Label>
        <Textarea rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} data-testid="plateau-edit-desc" />
      </div>
      <div>
        <Label>Nombre max de projets</Label>
        <Select value={String(form.max_members)} onValueChange={(v) => setForm({ ...form, max_members: Number(v) })}>
          <SelectTrigger data-testid="plateau-edit-max"><SelectValue /></SelectTrigger>
          <SelectContent>
            {[2, 3, 4, 5, 6].filter((n) => n >= Math.max(2, accepted)).map((n) => <SelectItem key={n} value={String(n)}>{n} projets</SelectItem>)}
          </SelectContent>
        </Select>
      </div>
      <div className="flex justify-end gap-2">
        <Button variant="outline" size="sm" onClick={onCancel} data-testid="plateau-edit-cancel">Annuler</Button>
        <Button size="sm" onClick={save} disabled={saving} data-testid="plateau-edit-save">
          {saving && <Loader2 className="w-4 h-4 animate-spin mr-1" />}Enregistrer
        </Button>
      </div>
    </div>
  );
}

function PlateauDetailModal({ plateau: initialPlateau, open, onClose, currentUserId, onDeleted }) {
  const navigate = useNavigate();
  const [fresh, setFresh] = useState(null);
  const [editing, setEditing] = useState(false);
  useEffect(() => { setEditing(false); }, [initialPlateau?.id, open]);
  const plateau = fresh && fresh.id === initialPlateau?.id ? fresh : initialPlateau;
  if (!plateau) return null;

  const refreshPlateau = async () => {
    try {
      const r = await axios.get(`${API}/plateaus/${plateau.id}`, { headers: authHeader() });
      setFresh(r.data);
    } catch {
      /* noop */
    }
    onDeleted && onDeleted();
  };
  const isAdmin = plateau.admin_user_id === currentUserId;
  const removeMember = async (m) => {
    const pending = m.status === "pending";
    if (!window.confirm(pending
      ? `Annuler l'invitation de ${m.project_name} ? La place sera libérée pour inviter un autre projet.`
      : `Retirer ${m.project_name} du plateau ? Il sera prévenu par notification.`)) return;
    try {
      const r = await axios.delete(`${API}/plateaus/${plateau.id}/members/${m.musician_id}`, { headers: authHeader(), params: m.band_id ? { band_id: m.band_id } : {} });
      toast.success(pending ? `Invitation de ${m.project_name} annulée — place libérée` : `${m.project_name} a été retiré du plateau`);
      setFresh(r.data);
      onDeleted && onDeleted();
    } catch (e) {
      const d = e.response?.data?.detail;
      toast.error(typeof d === "string" ? d : d?.message || "Erreur");
    }
  };
  const canApply = isAdmin && plateau.status === "active";

  const handleDelete = async () => {
    if (!window.confirm("Supprimer définitivement ce plateau ? Les membres seront notifiés.")) return;
    try {
      await axios.delete(`${API}/plateaus/${plateau.id}`, { headers: authHeader() });
      toast.success("Plateau supprimé");
      onDeleted && onDeleted();
      onClose();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Erreur lors de la suppression");
    }
  };

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="max-w-xl max-h-[90vh] overflow-y-auto" data-testid="plateau-detail-modal">
        <DialogHeader>
          <DialogTitle>🎸 {plateau.title}</DialogTitle>
          <DialogDescription>
            Admin : <b>{plateau.members?.[0]?.project_name || plateau.admin_name}</b> · {plateau.members?.filter((m) => m.status === "accepted").length}/{plateau.max_members} membres
          </DialogDescription>
        </DialogHeader>

        {editing ? (
          <PlateauEditForm
            plateau={plateau}
            onCancel={() => setEditing(false)}
            onSaved={(p) => { setFresh(p); setEditing(false); onDeleted && onDeleted(); }}
          />
        ) : plateau.description && (
          <p className="text-sm text-muted-foreground whitespace-pre-line">{plateau.description}</p>
        )}

        <div className="space-y-2 mt-2">
          <h4 className="font-semibold text-sm">Membres du plateau</h4>
          {(plateau.members || []).map((m, idx) => (
            <div
              key={`${m.musician_id}-${m.band_id || "solo"}`}
              className="flex items-center justify-between gap-3 p-3 border rounded-lg"
            >
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <span className="font-medium truncate">{m.project_name}</span>
                  {idx === 0 ? (
                    <Badge variant="outline" className="border-primary/50 text-primary" data-testid={`plateau-member-admin-${plateau.id}`}>👑 Admin</Badge>
                  ) : (
                  <Badge
                    variant="outline"
                    className={
                      m.status === "accepted"
                        ? "border-emerald-500/50 text-emerald-400"
                        : m.status === "rejected"
                        ? "border-red-500/50 text-red-400"
                        : "border-amber-500/50 text-amber-400"
                    }
                  >
                    {m.status === "accepted" ? "✓ Accepté" : m.status === "rejected" ? "✗ Refusé" : "⏳ En attente"}
                  </Badge>
                  )}
                </div>
                {m.music_styles?.length > 0 && (
                  <p className="text-xs text-muted-foreground truncate">
                    {m.music_styles.join(", ")}
                  </p>
                )}
              </div>
              <div className="flex gap-2 shrink-0">
                <Button
                  size="sm"
                  variant="outline"
                  data-testid={`plateau-view-profile-${m.musician_id}`}
                  onClick={() => navigate(`/musician/${m.musician_id}`)}
                >
                  <Eye className="w-4 h-4 mr-1" /> Voir profil
                </Button>
                {isAdmin && m.user_id !== currentUserId && (
                  <Button
                    size="sm"
                    variant="outline"
                    className="border-red-500/40 text-red-400 hover:bg-red-500/10"
                    data-testid={`plateau-remove-member-${m.musician_id}-${m.band_id || "solo"}`}
                    onClick={() => removeMember(m)}
                  >
                    <UserMinus className="w-4 h-4 mr-1" /> {m.status === "pending" ? "Annuler" : "Retirer"}
                  </Button>
                )}
              </div>
            </div>
          ))}
        </div>

        {isAdmin && !editing && (
          <InviteMembersSection plateau={plateau} onChanged={(p) => { setFresh(p); onDeleted && onDeleted(); }} />
        )}

        {isAdmin && plateau.status !== "active" && (
          <JoinRequestsSection plateauId={plateau.id} onChanged={refreshPlateau} />
        )}

        <PlateauActivitySection
          plateauId={plateau.id}
          enabled={open && (plateau.members || []).some((m) => m.user_id === currentUserId && m.status === "accepted")}
        />

        {canApply && (
          <p className="text-xs text-muted-foreground mt-3" data-testid="plateau-apply-hint">
            📨 Plateau complet : proposez-le à un établissement depuis « Candidature plateau ».
          </p>
        )}

        <DialogFooter className="mt-4 gap-2">
          {isAdmin && !editing && (
            <Button variant="outline" onClick={() => setEditing(true)} data-testid="plateau-edit-btn">
              <Pencil className="w-4 h-4 mr-1" /> Modifier
            </Button>
          )}
          {isAdmin && (
            <Button variant="destructive" onClick={handleDelete} data-testid="plateau-delete-btn">
              <Trash2 className="w-4 h-4 mr-1" /> Supprimer le plateau
            </Button>
          )}
          <Button variant="outline" onClick={onClose}>Fermer</Button>
        </DialogFooter>
      </DialogContent>

    </Dialog>
  );
}

function CreatePlateauForm({ profile, onCreated }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [maxMembers, setMaxMembers] = useState(4);
  const [search, setSearch] = useState("");
  const [selected, setSelected] = useState([]); // [{ musician_id, band_id?, project_kind, label }]
  const [saving, setSaving] = useState(false);
  const myBands = useMemo(
    () => (profile?.bands || []).filter((b) => (b.id || b.band_id) && b.is_admin !== false).map((b) => ({ id: b.id || b.band_id, name: b.name || "Groupe", solo: b.band_type === "Solo" })),
    [profile]
  );
  // Uniquement les vrais projets (groupes / projets Solo) ; « solo » seulement si aucun projet
  const [adminProject, setAdminProject] = useState("solo");
  useEffect(() => { if (myBands.length && adminProject === "solo") setAdminProject(myBands[0].id); }, [myBands, adminProject]);

  const { loading, availableProjects } = useProjectDirectory(profile?.user_id, search);

  const toggleSelect = (p) => {
    const key = `${p.musician_id}-${p.band_id || "solo"}`;
    const already = selected.find((s) => `${s.musician_id}-${s.band_id || "solo"}` === key);
    if (already) {
      setSelected((prev) => prev.filter((s) => `${s.musician_id}-${s.band_id || "solo"}` !== key));
    } else {
      if (selected.length + 1 >= maxMembers) {
        toast.error(`Max ${maxMembers - 1} invités (vous comptez comme 1)`);
        return;
      }
      setSelected((prev) => [...prev, p]);
    }
  };

  const handleSubmit = async () => {
    if (!title.trim()) return toast.error("Le titre est requis");
    if (selected.length < 1) return toast.error("Invite au moins 1 projet (en plus de toi)");
    setSaving(true);
    try {
      const payload = {
        title: title.trim(),
        description: description.trim(),
        max_members: maxMembers,
        admin_project: adminProject === "solo"
          ? { project_kind: "solo", band_id: null }
          : { project_kind: "band", band_id: adminProject },
        invited_members: selected.map((s) => ({
          musician_id: s.musician_id,
          project_kind: s.project_kind,
          band_id: s.band_id,
        })),
      };
      await axios.post(`${API}/plateaus`, payload, { headers: authHeader() });
      toast.success("Plateau créé ! Invitations envoyées 🎸");
      setTitle(""); setDescription(""); setSelected([]); setSearch(""); setAdminProject(myBands[0]?.id || "solo");
      onCreated && onCreated();
    } catch (e) {
      const d = e.response?.data?.detail;
      toast.error(typeof d === "string" ? d : d?.message || "Erreur à la création");
    }
    setSaving(false);
  };

  return (
    <div className="space-y-5" data-testid="plateau-create-form">
      <div className="grid gap-4 md:grid-cols-2">
        <div>
          <Label>Titre du plateau *</Label>
          <Input
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Soirée Rock Trio"
            data-testid="plateau-title-input"
          />
        </div>
        <div>
          <Label>Nombre max de projets (2 à 6)</Label>
          <Select value={String(maxMembers)} onValueChange={(v) => setMaxMembers(Number(v))}>
            <SelectTrigger data-testid="plateau-max-select"><SelectValue /></SelectTrigger>
            <SelectContent>
              {[2,3,4,5,6].map((n) => <SelectItem key={n} value={String(n)}>{n} projets</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div>
        <Label>Je participe avec</Label>
        <Select value={adminProject} onValueChange={setAdminProject}>
          <SelectTrigger data-testid="plateau-admin-project-select"><SelectValue /></SelectTrigger>
          <SelectContent>
            {!myBands.length && <SelectItem value="solo" data-testid="plateau-admin-project-solo">{profile?.pseudo || "Moi"} (en mon nom)</SelectItem>}
            {myBands.map((b) => (
              <SelectItem key={b.id} value={b.id} data-testid={`plateau-admin-project-${b.id}`}>{b.solo ? "🎤" : "🎸"} {b.name}{b.solo ? " (Solo)" : ""}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div>
        <Label>Description du plateau</Label>
        <Textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Décris l'ambiance, la soirée, le concept…"
          rows={2}
          data-testid="plateau-desc-input"
        />
      </div>

      <div>
        <Label>Sélection des projets ({selected.length} / {maxMembers - 1} max)</Label>
        <Input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Rechercher un musicien, groupe, ville, style…"
          className="mb-2"
          data-testid="plateau-search-input"
        />
        {selected.length > 0 && (
          <div className="flex flex-wrap gap-2 mb-3 p-3 bg-primary/5 rounded-lg">
            {selected.map((s) => (
              <Badge
                key={`sel-${s.musician_id}-${s.band_id || "solo"}`}
                className="bg-primary/20 text-primary border-primary/30 cursor-pointer"
                onClick={() => toggleSelect(s)}
              >
                {s.label} ✕
              </Badge>
            ))}
          </div>
        )}
        <div className="max-h-72 overflow-y-auto border rounded-lg">
          {loading ? (
            <div className="p-6 text-center text-sm text-muted-foreground"><Loader2 className="w-5 h-5 animate-spin inline mr-2" /> Chargement…</div>
          ) : availableProjects.length === 0 ? (
            <div className="p-6 text-center text-sm text-muted-foreground">Aucun projet trouvé</div>
          ) : (
            availableProjects.map((p) => {
              const key = `${p.musician_id}-${p.band_id || "solo"}`;
              const isSel = !!selected.find((s) => `${s.musician_id}-${s.band_id || "solo"}` === key);
              return (
                <div
                  key={key}
                  onClick={() => toggleSelect(p)}
                  data-testid={`plateau-project-${key}`}
                  className={`p-3 cursor-pointer border-b last:border-b-0 hover:bg-muted/30 ${
                    isSel ? "bg-primary/10" : ""
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <p className="font-medium truncate">
                        {p.label}
                        <span className="text-xs text-muted-foreground ml-1">
                          · {p.project_kind === "solo" ? "Solo" : "Groupe"}
                        </span>
                      </p>
                      <p className="text-xs text-muted-foreground truncate">{p.sub}</p>
                    </div>
                    <input type="checkbox" checked={isSel} readOnly className="pointer-events-none" />
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>

      <Button
        className="w-full"
        onClick={handleSubmit}
        disabled={saving}
        data-testid="plateau-submit-btn"
      >
        {saving ? <Loader2 className="w-4 h-4 animate-spin mr-2" /> : <Plus className="w-4 h-4 mr-2" />}
        Créer le plateau et envoyer les invitations
      </Button>
    </div>
  );
}

function JoinPlateauBrowser({ profile }) {
  const [plateaus, setPlateaus] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);
  const [filters, setFilters] = useState({ country: "", region: "", department: "", music_style: "" });
  const [detail, setDetail] = useState(null);
  const [joinTarget, setJoinTarget] = useState(null);
  const [myProjects, setMyProjects] = useState([]);
  const [selectedProject, setSelectedProject] = useState("");

  const fetchOpen = async () => {
    setLoading(true);
    try {
      const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v));
      const r = await axios.get(`${API}/plateaus/open`, { headers: authHeader(), params });
      setPlateaus(Array.isArray(r.data) ? r.data : []);
    } catch {
      setPlateaus([]);
    }
    setSearched(true);
    setLoading(false);
  };

  useEffect(() => {
    // Charge mes projets (solo + bands) depuis le profil
    if (!profile) return;
    const projects = [];
    projects.push({
      value: `solo-${profile.id}`,
      label: `${profile.pseudo || "Moi"} (solo)`,
      musician_id: profile.id,
      project_kind: "solo",
      band_id: null,
    });
    (profile.bands || []).forEach((b) => {
      const bid = b.id || b.band_id;
      if (!bid || b.is_admin === false) return;
      projects.push({
        value: `band-${bid}`,
        label: b.name,
        musician_id: profile.id,
        project_kind: "band",
        band_id: bid,
      });
    });
    setMyProjects(projects);
    setSelectedProject(projects[0]?.value || "");
  }, [profile]);

  const submitJoin = async () => {
    const proj = myProjects.find((p) => p.value === selectedProject);
    if (!proj || !joinTarget) return;
    try {
      await axios.post(
        `${API}/plateaus/${joinTarget.id}/request-join`,
        {
          musician_id: proj.musician_id,
          project_kind: proj.project_kind,
          band_id: proj.band_id,
        },
        { headers: authHeader() }
      );
      toast.success("Demande envoyée à l'admin du plateau 📨");
      setJoinTarget(null);
      if (searched) fetchOpen();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Erreur lors de la demande");
    }
  };

  return (
    <div className="space-y-4">
      {/* Filtres */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
        <Input
          placeholder="Pays"
          value={filters.country}
          onChange={(e) => setFilters((f) => ({ ...f, country: e.target.value }))}
          data-testid="plateau-filter-country"
        />
        <Input
          placeholder="Région"
          value={filters.region}
          onChange={(e) => setFilters((f) => ({ ...f, region: e.target.value }))}
          data-testid="plateau-filter-region"
        />
        <Input
          placeholder="Département"
          value={filters.department}
          onChange={(e) => setFilters((f) => ({ ...f, department: e.target.value }))}
          data-testid="plateau-filter-department"
        />
        <Select value={filters.music_style || "all"} onValueChange={(v) => setFilters((f) => ({ ...f, music_style: v === "all" ? "" : v }))}>
          <SelectTrigger data-testid="plateau-filter-style"><SelectValue placeholder="Tous les styles" /></SelectTrigger>
          <SelectContent className="max-h-[300px]">
            <SelectItem value="all">Tous les styles</SelectItem>
            {MUSIC_STYLES_LIST.map((st) => <SelectItem key={st} value={st}>{st}</SelectItem>)}
          </SelectContent>
        </Select>
      </div>
      <Button onClick={fetchOpen} disabled={loading} className="rounded-full gap-2" data-testid="plateau-search-btn">
        <Search className="w-4 h-4" /> Rechercher
      </Button>

      {!searched && !loading ? (
        <div className="text-center py-10 text-muted-foreground" data-testid="plateau-search-hint">
          Choisissez vos filtres (ou laissez vide) puis cliquez sur « Rechercher ».
        </div>
      ) : loading ? (
        <div className="text-center py-10 text-muted-foreground">
          <Loader2 className="w-5 h-5 animate-spin inline mr-2" /> Chargement…
        </div>
      ) : plateaus.length === 0 ? (
        <div className="text-center py-10 text-muted-foreground">
          Aucun plateau avec places vacantes pour l'instant.
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {plateaus.map((p) => (
            <PlateauCard
              key={p.id}
              plateau={p}
              onOpenDetail={setDetail}
              onOpenJoin={setJoinTarget}
              canJoin
            />
          ))}
        </div>
      )}

      <PlateauDetailModal
        plateau={detail}
        open={!!detail}
        onClose={() => setDetail(null)}
        currentUserId={profile?.user_id}
      />

      {/* Modal de proposition de projet */}
      <Dialog open={!!joinTarget} onOpenChange={(o) => !o && setJoinTarget(null)}>
        <DialogContent data-testid="plateau-join-modal">
          <DialogHeader>
            <DialogTitle>Proposer mon projet</DialogTitle>
            <DialogDescription>
              Plateau "{joinTarget?.title}" · Admin : {joinTarget?.members?.[0]?.project_name || joinTarget?.admin_name}
            </DialogDescription>
          </DialogHeader>
          <div>
            <Label>Quel projet veux-tu proposer ?</Label>
            <Select value={selectedProject} onValueChange={setSelectedProject}>
              <SelectTrigger data-testid="plateau-join-project-select"><SelectValue /></SelectTrigger>
              <SelectContent>
                {myProjects.map((p) => (
                  <SelectItem key={p.value} value={p.value}>{p.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setJoinTarget(null)}>Annuler</Button>
            <Button onClick={submitJoin} data-testid="plateau-join-submit">Envoyer la demande</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

function MyPlateausList({ profile, refreshKey, onDeleted }) {
  const [plateaus, setPlateaus] = useState([]);
  const [loading, setLoading] = useState(false);
  const [detail, setDetail] = useState(null);
  const [pendingInvite, setPendingInvite] = useState(null);

  const fetchMine = async () => {
    setLoading(true);
    try {
      const r = await axios.get(`${API}/plateaus/my`, { headers: authHeader() });
      const list = Array.isArray(r.data) ? r.data : [];
      setPlateaus(list);
      // Détecte invitation pending pour l'utilisateur courant
      const invite = list.find((p) =>
        p.members?.some((m) => m.user_id === profile?.user_id && m.status === "pending")
      );
      if (invite) setPendingInvite(invite);
    } catch {
      setPlateaus([]);
    }
    setLoading(false);
  };

  useEffect(() => { fetchMine(); }, [refreshKey, profile?.user_id]); // eslint-disable-line

  const respondInvite = async (accept) => {
    if (!pendingInvite) return;
    try {
      const myMember = pendingInvite.members.find((m) => m.user_id === profile?.user_id && m.status === "pending");
      await axios.post(
        `${API}/plateaus/${pendingInvite.id}/respond`,
        { accept, musician_id: myMember?.musician_id },
        { headers: authHeader() }
      );
      toast.success(accept ? "Invitation acceptée 🎸" : "Invitation refusée");
      setPendingInvite(null);
      fetchMine();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Erreur");
    }
  };

  if (loading && plateaus.length === 0) {
    return <div className="text-center py-6 text-muted-foreground"><Loader2 className="w-5 h-5 animate-spin inline mr-2" /> Chargement…</div>;
  }

  return (
    <div className="space-y-4">
      {plateaus.length === 0 ? (
        <div className="text-center py-8 text-muted-foreground border rounded-lg">
          <Users className="w-10 h-10 mx-auto mb-2 opacity-50" />
          <p>Aucun plateau pour l'instant.</p>
          <p className="text-xs">Crée-en un ou intègre un plateau existant depuis le menu déroulant ci-dessus.</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {plateaus.map((p) => (
            <PlateauCard key={p.id} plateau={p} onOpenDetail={setDetail} isAdmin={p.admin_user_id === profile?.user_id} />
          ))}
        </div>
      )}

      <PlateauDetailModal
        plateau={detail}
        open={!!detail}
        onClose={() => setDetail(null)}
        currentUserId={profile?.user_id}
        onDeleted={() => { fetchMine(); onDeleted && onDeleted(); }}
      />

      {/* Popup invitation accept/refuse */}
      <Dialog open={!!pendingInvite} onOpenChange={(o) => !o && setPendingInvite(null)}>
        <DialogContent data-testid="plateau-invite-modal">
          <DialogHeader>
            <DialogTitle>🎸 Invitation à un plateau</DialogTitle>
            <DialogDescription>
              <b>{pendingInvite?.admin_name}</b> t'invite à rejoindre le plateau "{pendingInvite?.title}".
            </DialogDescription>
          </DialogHeader>
          {pendingInvite?.description && (
            <p className="text-sm text-muted-foreground">{pendingInvite.description}</p>
          )}
          <DialogFooter className="gap-2">
            <Button variant="outline" onClick={() => respondInvite(false)} data-testid="plateau-invite-refuse">Refuser</Button>
            <Button onClick={() => respondInvite(true)} data-testid="plateau-invite-accept">Accepter</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

export default function PlateauxTab({ profile }) {
  const [mode, setMode] = useState("list"); // list | create | join | apply
  const [refreshKey, setRefreshKey] = useState(0);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div>
          <h2 className="font-heading font-bold text-2xl">🎸 Plateaux</h2>
          <p className="text-sm text-muted-foreground">
            Organise des soirées multi-artistes ou rejoins un plateau existant.
          </p>
        </div>
        <Select value={mode} onValueChange={setMode}>
          <SelectTrigger className="w-full sm:w-64" data-testid="plateau-mode-select">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="list">📋 Mes plateaux</SelectItem>
            <SelectItem value="create">➕ Créer un plateau</SelectItem>
            <SelectItem value="join">🔗 Intégrer un plateau</SelectItem>
            <SelectItem value="apply">📨 Candidature plateau</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {mode === "list" && (
        <MyPlateausList
          profile={profile}
          refreshKey={refreshKey}
          onDeleted={() => setRefreshKey((k) => k + 1)}
        />
      )}
      {mode === "create" && (
        <CreatePlateauForm
          profile={profile}
          onCreated={() => { setMode("list"); setRefreshKey((k) => k + 1); }}
        />
      )}
      {mode === "join" && <JoinPlateauBrowser profile={profile} />}
      {mode === "apply" && <PlateauCandidatureBrowser profile={profile} />}
    </div>
  );
}
