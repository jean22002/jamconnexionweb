import { useEffect, useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Repeat, Trash2 } from "lucide-react";
import { Button } from "../../../components/ui/button";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const KIND = { jam: "jams", karaoke: "karaoke", spectacle: "spectacle" };
const auth = () => ({ headers: { Authorization: `Bearer ${localStorage.getItem("token")}` } });
const refresh = () => window.dispatchEvent(new Event("venue-events-refresh"));

// Build 327af — infos de la série hebdomadaire de l'événement ouvert
export const useSeriesInfo = (event, type) => {
  const [info, setInfo] = useState(null);
  const kind = KIND[type];
  const sid = event?.series_id;
  useEffect(() => {
    setInfo(null);
    if (!kind || !sid) return;
    axios.get(`${API}/venues/me/series/${kind}/${sid}`, auth()).then((r) => {
      const fromHere = r.data.dates.filter((d) => d >= event.date).length;
      if (r.data.count > 1) setInfo({ ...r.data, fromHere, kind, sid });
    }).catch(() => {});
  }, [kind, sid]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!info) return null;
  return {
    ...info,
    saveAll: async (ev) => {
      try {
        const r = await axios.put(`${API}/venues/me/series/${kind}/${sid}`, { ...ev, from_date: ev.date }, auth());
        toast.success(`${r.data.updated} dates de la série modifiées`); refresh();
      } catch (e) { toast.error(e?.response?.data?.detail || "Modification de la série impossible"); throw e; }
    },
  };
};

export const SeriesActions = ({ info, event, isEditing, applyAll, setApplyAll, onDone }) => {
  if (!info) return null;
  const removeAll = async () => {
    if (!window.confirm(`Supprimer les ${info.fromHere} dates de la série à partir du ${new Date(`${event.date}T12:00:00`).toLocaleDateString("fr-FR")} ?`)) return;
    try {
      const r = await axios.delete(`${API}/venues/me/series/${info.kind}/${info.sid}`, { ...auth(), params: { from_date: event.date } });
      toast.success(`${r.data.deleted} dates supprimées`); refresh(); onDone();
    } catch (e) { toast.error(e?.response?.data?.detail || "Suppression de la série impossible"); }
  };
  return (
    <div className="mt-6 p-3 rounded-lg border border-primary/30 bg-primary/5 space-y-2" data-testid="series-actions">
      <p className="text-sm flex items-center gap-2"><Repeat className="w-4 h-4 text-primary" />
        Date d’une série hebdomadaire ({info.count} dates, {info.fromHere} à partir de celle-ci)</p>
      {isEditing ? (
        <label className="flex items-center gap-2 text-sm cursor-pointer">
          <input type="checkbox" className="w-4 h-4" checked={applyAll} onChange={(e) => setApplyAll(e.target.checked)} data-testid="series-apply-all" />
          Appliquer ces modifications à cette date et aux {info.fromHere - 1} suivantes (les dates ne changent pas)
        </label>
      ) : (
        <Button variant="outline" size="sm" className="rounded-full text-red-300" onClick={removeAll} data-testid="series-delete-all">
          <Trash2 className="w-4 h-4 mr-1" /> Supprimer cette date et les {info.fromHere - 1} suivantes
        </Button>
      )}
    </div>
  );
};
