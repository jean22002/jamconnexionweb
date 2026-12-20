import { useEffect, useState } from 'react';
import axios from 'axios';

const API = process.env.REACT_APP_BACKEND_URL;

// « plus de » : arrondi à la dizaine (centaine au-delà de 1000)
const atLeast = (n) => (n >= 1000 ? Math.floor(n / 100) * 100 : n >= 10 ? Math.floor(n / 10) * 10 : n);

export const CommunityCounts = () => {
  const [c, setC] = useState(null);
  useEffect(() => {
    axios.get(`${API}/api/stats/counts`).then((r) => setC(r.data.registered)).catch(() => {});
  }, []);
  if (!c) return null;
  return (
    <span data-testid="community-counts-banner">
      🎉 Déjà plus de <strong data-testid="community-count-venues">{atLeast(c.venue)}</strong> établissements,{' '}
      <strong data-testid="community-count-musicians">{atLeast(c.musician)}</strong> musiciens & artistes et{' '}
      <strong data-testid="community-count-melomanes">{atLeast(c.melomane)}</strong> mélomanes sur Jam Connexion
    </span>
  );
};
