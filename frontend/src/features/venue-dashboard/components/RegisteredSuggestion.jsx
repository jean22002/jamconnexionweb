import { useEffect, useState } from "react";
import axios from "axios";
import { Link2 } from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const norm = (s) => String(s || "").trim().toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");

// Build 327u — groupe (band) ou projet Solo animateur / artiste (jams, karaoke, spectacle) inscrit portant exactement ce nom
export const findRegistered = async (name, kind = "band") => {
  if (norm(name).length < 2) return null;
  const headers = { Authorization: `Bearer ${localStorage.getItem("token")}` };
  try {
    const res = kind === "band"
      ? await axios.get(`${API}/bands/search`, { params: { query: name.trim() }, headers })
      : await axios.get(`${API}/jam-hosts/search`, { params: { query: name.trim(), kind }, headers });
    return (res.data || []).find((x) => norm(x.name) === norm(name)) || null;
  } catch (e) {
    return null;
  }
};

// Suggestion automatique : « X est inscrit sur Jam — Rattacher »
export const RegisteredSuggestion = ({ name, kind = "band", onLink, testId = "registered-suggestion" }) => {
  const [match, setMatch] = useState(null);
  useEffect(() => {
    setMatch(null);
    const t = setTimeout(async () => setMatch(await findRegistered(name, kind)), 400);
    return () => clearTimeout(t);
  }, [name, kind]);
  if (!match) return null;
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 p-3 rounded-lg bg-green-500/10 border border-green-500/30" data-testid={testId}>
      <p className="text-xs text-green-300">
        « {match.name} » est inscrit sur Jam{match.city ? ` (${match.city})` : ""} : rattachez-le pour que la date arrive dans son planning.
      </p>
      <button type="button" onClick={() => { onLink(match); setMatch(null); }} data-testid={`${testId}-link`}
        className="inline-flex items-center gap-1 px-3 h-8 rounded-full bg-green-500/20 hover:bg-green-500/30 text-xs text-white">
        <Link2 className="w-3.5 h-3.5" /> Rattacher
      </button>
    </div>
  );
};

export const bandFromMatch = (b) => ({
  name: b.name, id: b.id || b.band_id || null, musician_id: b.musician_id || null,
  members_count: b.members_count || null, photo: b.photo || null,
});
